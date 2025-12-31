"""
Main agent implementation with sandboxed code execution.
"""

import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from .config import AgentConfig, LLMProvider
from .prompts import build_system_prompt
from .sandbox import Sandbox, SandboxResult


@dataclass
class Message:
    """A message in the conversation."""
    role: str  # "user", "assistant", "system"
    content: str


@dataclass
class AgentStep:
    """A single step in the agent's execution."""
    thought: str
    code: Optional[str]
    result: Optional[SandboxResult]
    

@dataclass
class AgentRun:
    """Complete record of an agent run."""
    task: str
    steps: list[AgentStep] = field(default_factory=list)
    final_answer: Optional[str] = None
    success: bool = False
    total_tokens: int = 0


class SandboxedAgent:
    """
    An agent that accomplishes tasks by generating and executing code in a sandbox.
    
    Unlike tool-based agents that call predefined functions, this agent writes
    arbitrary Python code to solve problems, giving it more flexibility while
    maintaining safety through sandboxed execution.
    """
    
    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        api_key: Optional[str] = None
    ):
        self.config = config or AgentConfig()
        self.api_key = api_key
        self.sandbox = Sandbox(self.config.sandbox)
        self.messages: list[Message] = []
        self.context: dict[str, Any] = {}  # Persistent context across executions
        
        # Initialize LLM client
        self._init_llm_client()
    
    def _init_llm_client(self):
        """Initialize the appropriate LLM client."""
        if self.config.provider == LLMProvider.ANTHROPIC:
            try:
                from anthropic import Anthropic
                self.client = Anthropic(api_key=self.api_key)
            except ImportError:
                raise ImportError("anthropic package required. Run: pip install anthropic")
        elif self.config.provider == LLMProvider.OPENAI:
            try:
                from openai import OpenAI
                self.client = OpenAI(api_key=self.api_key)
            except ImportError:
                raise ImportError("openai package required. Run: pip install openai")
        else:
            raise ValueError(f"Unknown provider: {self.config.provider}")
    
    def run(self, task: str) -> AgentRun:
        """
        Run the agent on a task.
        
        Args:
            task: The task description for the agent to accomplish.
            
        Returns:
            AgentRun with the complete execution history and result.
        """
        run = AgentRun(task=task)
        
        # Initialize conversation
        self.messages = [
            Message(role="user", content=task)
        ]
        
        if self.config.verbose:
            self._print_header(f"Task: {task}")
        
        for iteration in range(self.config.max_iterations):
            if self.config.verbose:
                self._print_header(f"Iteration {iteration + 1}/{self.config.max_iterations}")
            
            # Get LLM response
            response = self._get_llm_response()
            
            if self.config.verbose:
                self._print_section("Assistant", response)
            
            # Extract and execute any code blocks
            code_blocks = self._extract_code_blocks(response)
            
            step = AgentStep(
                thought=response,
                code=code_blocks[0] if code_blocks else None,
                result=None
            )
            
            if code_blocks:
                # Execute the first code block
                code = code_blocks[0]
                
                if self.config.verbose:
                    self._print_section("Executing Code", code)
                
                result = self.sandbox.execute(code, self.context)
                step.result = result
                
                if self.config.verbose:
                    self._print_section("Result", result.to_context_string())
                
                # Update context with result
                if result.return_value is not None:
                    self.context["last_result"] = result.return_value
                
                # Add result to conversation
                self.messages.append(Message(role="assistant", content=response))
                self.messages.append(Message(
                    role="user",
                    content=f"Code execution result:\n{result.to_context_string()}"
                ))
            else:
                # No code to execute - this might be the final answer
                run.final_answer = response
                run.success = True
                run.steps.append(step)
                break
            
            run.steps.append(step)
            
            # Check if agent indicates completion
            if self._is_task_complete(response, step.result):
                run.final_answer = response
                run.success = True
                break
        
        return run
    
    def _get_llm_response(self) -> str:
        """Get a response from the LLM."""
        system_prompt = build_system_prompt(self.config.system_prompt_additions)
        
        if self.config.provider == LLMProvider.ANTHROPIC:
            response = self.client.messages.create(
                model=self.config.model,
                max_tokens=self.config.max_tokens,
                temperature=self.config.temperature,
                system=system_prompt,
                messages=[
                    {"role": m.role, "content": m.content}
                    for m in self.messages
                ]
            )
            return response.content[0].text
            
        elif self.config.provider == LLMProvider.OPENAI:
            messages = [{"role": "system", "content": system_prompt}]
            messages.extend([
                {"role": m.role, "content": m.content}
                for m in self.messages
            ])
            
            response = self.client.chat.completions.create(
                model=self.config.model,
                max_tokens=self.config.max_tokens,
                temperature=self.config.temperature,
                messages=messages
            )
            return response.choices[0].message.content
    
    def _extract_code_blocks(self, text: str) -> list[str]:
        """Extract Python code blocks from text."""
        # Match ```python ... ``` or ``` ... ``` blocks
        pattern = r"```(?:python)?\s*\n(.*?)```"
        matches = re.findall(pattern, text, re.DOTALL)
        return [m.strip() for m in matches if m.strip()]
    
    def _is_task_complete(self, response: str, result: Optional[SandboxResult]) -> bool:
        """
        Determine if the agent has completed its task.
        
        This is a heuristic - could be made more sophisticated.
        """
        completion_indicators = [
            "task is complete",
            "task complete",
            "successfully completed",
            "here is the final",
            "the answer is",
            "in conclusion",
            "to summarize",
        ]
        
        response_lower = response.lower()
        
        # Check for completion indicators
        for indicator in completion_indicators:
            if indicator in response_lower:
                return True
        
        # If no code was executed and response seems complete
        if result is None and len(response) > 100:
            # No code block might mean final answer
            return "```" not in response
        
        return False
    
    def _print_header(self, text: str):
        """Print a formatted header."""
        try:
            from rich.console import Console
            from rich.panel import Panel
            console = Console()
            console.print(Panel(text, style="bold blue"))
        except ImportError:
            print(f"\n{'='*60}\n{text}\n{'='*60}")
    
    def _print_section(self, title: str, content: str):
        """Print a formatted section."""
        try:
            from rich.console import Console
            from rich.syntax import Syntax
            from rich.panel import Panel
            
            console = Console()
            
            if title == "Executing Code":
                syntax = Syntax(content, "python", theme="monokai", line_numbers=True)
                console.print(Panel(syntax, title=title, border_style="green"))
            else:
                console.print(Panel(content, title=title))
        except ImportError:
            print(f"\n--- {title} ---\n{content}\n")
    
    def reset(self):
        """Reset the agent state for a new task."""
        self.messages = []
        self.context = {}


class StreamingSandboxedAgent(SandboxedAgent):
    """
    A variant of SandboxedAgent that supports streaming responses.
    """
    
    def run_streaming(
        self,
        task: str,
        on_token: Optional[Callable[[str], None]] = None,
        on_code_start: Optional[Callable[[], None]] = None,
        on_code_complete: Optional[Callable[[SandboxResult], None]] = None
    ) -> AgentRun:
        """
        Run the agent with streaming output.
        
        Args:
            task: The task to accomplish
            on_token: Callback for each token
            on_code_start: Callback when code execution starts
            on_code_complete: Callback when code execution completes
        """
        run = AgentRun(task=task)
        self.messages = [Message(role="user", content=task)]
        
        for iteration in range(self.config.max_iterations):
            # Stream LLM response
            response = self._stream_llm_response(on_token)
            
            # Extract and execute code
            code_blocks = self._extract_code_blocks(response)
            
            step = AgentStep(
                thought=response,
                code=code_blocks[0] if code_blocks else None,
                result=None
            )
            
            if code_blocks:
                if on_code_start:
                    on_code_start()
                
                result = self.sandbox.execute(code_blocks[0], self.context)
                step.result = result
                
                if on_code_complete:
                    on_code_complete(result)
                
                if result.return_value is not None:
                    self.context["last_result"] = result.return_value
                
                self.messages.append(Message(role="assistant", content=response))
                self.messages.append(Message(
                    role="user",
                    content=f"Code execution result:\n{result.to_context_string()}"
                ))
            else:
                run.final_answer = response
                run.success = True
                run.steps.append(step)
                break
            
            run.steps.append(step)
            
            if self._is_task_complete(response, step.result):
                run.final_answer = response
                run.success = True
                break
        
        return run
    
    def _stream_llm_response(
        self,
        on_token: Optional[Callable[[str], None]] = None
    ) -> str:
        """Stream response from LLM."""
        system_prompt = build_system_prompt(self.config.system_prompt_additions)
        full_response = ""
        
        if self.config.provider == LLMProvider.ANTHROPIC:
            with self.client.messages.stream(
                model=self.config.model,
                max_tokens=self.config.max_tokens,
                temperature=self.config.temperature,
                system=system_prompt,
                messages=[
                    {"role": m.role, "content": m.content}
                    for m in self.messages
                ]
            ) as stream:
                for text in stream.text_stream:
                    full_response += text
                    if on_token:
                        on_token(text)
                        
        elif self.config.provider == LLMProvider.OPENAI:
            messages = [{"role": "system", "content": system_prompt}]
            messages.extend([
                {"role": m.role, "content": m.content}
                for m in self.messages
            ])
            
            stream = self.client.chat.completions.create(
                model=self.config.model,
                max_tokens=self.config.max_tokens,
                temperature=self.config.temperature,
                messages=messages,
                stream=True
            )
            
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    text = chunk.choices[0].delta.content
                    full_response += text
                    if on_token:
                        on_token(text)
        
        return full_response
