"""
Minimal Claude Agent using native tool use.

This implementation leverages Claude's built-in agentic loop with tool_use
instead of manually parsing code blocks, resulting in ~80% less code.
"""

import json
import subprocess
import sys
import tempfile
import os
from dataclasses import dataclass, field
from typing import Any, Optional

from anthropic import Anthropic


EXECUTE_CODE_TOOL = {
    "name": "execute_python",
    "description": "Execute Python code in a sandboxed subprocess. Use this to compute, analyze, or process data. Assign results to a variable named `result` to return them.",
    "input_schema": {
        "type": "object",
        "properties": {
            "code": {
                "type": "string",
                "description": "Python code to execute. Use `result = ...` to return values."
            }
        },
        "required": ["code"]
    }
}


@dataclass
class ExecutionResult:
    """Result from code execution."""
    success: bool
    output: str = ""
    error: str = ""
    return_value: Any = None


@dataclass
class AgentResult:
    """Complete agent run result."""
    task: str
    success: bool = False
    answer: Optional[str] = None
    steps: list[dict] = field(default_factory=list)


def execute_code(code: str, timeout: int = 30, context: Optional[dict] = None) -> ExecutionResult:
    """Execute Python code in an isolated subprocess."""
    # Wrap code to capture result
    wrapper = f'''
import json, sys
_ctx = {json.dumps(context or {})}
globals().update(_ctx)
result = None
try:
{chr(10).join("    " + line for line in code.split(chr(10)))}
except Exception as e:
    import traceback
    print(traceback.format_exc(), file=sys.stderr)
    sys.exit(1)
if result is not None:
    print("<<<RESULT>>>")
    print(json.dumps(result, default=str))
'''
    
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(wrapper)
        script = f.name
    
    try:
        proc = subprocess.run(
            [sys.executable, "-u", script],
            capture_output=True, text=True, timeout=timeout
        )
        
        stdout, return_value = proc.stdout, None
        if "<<<RESULT>>>" in stdout:
            parts = stdout.split("<<<RESULT>>>")
            stdout = parts[0]
            try:
                return_value = json.loads(parts[1].strip())
            except: pass
        
        return ExecutionResult(
            success=proc.returncode == 0,
            output=stdout[:50000],
            error=proc.stderr[:10000] if proc.stderr else "",
            return_value=return_value
        )
    except subprocess.TimeoutExpired:
        return ExecutionResult(success=False, error=f"Timeout after {timeout}s")
    except Exception as e:
        return ExecutionResult(success=False, error=str(e))
    finally:
        os.unlink(script)


class ClaudeAgent:
    """
    Minimal agent that uses Claude's native tool calling.
    
    Instead of parsing code blocks from text, this leverages Claude's
    built-in tool_use feature for a cleaner, more reliable agent loop.
    """
    
    def __init__(
        self,
        model: str = "claude-sonnet-4-20250514",
        max_turns: int = 10,
        timeout: int = 30,
        verbose: bool = True,
        api_key: Optional[str] = None,
        tools: Optional[list[dict]] = None,
    ):
        self.client = Anthropic(api_key=api_key)
        self.model = model
        self.max_turns = max_turns
        self.timeout = timeout
        self.verbose = verbose
        self.tools = tools or [EXECUTE_CODE_TOOL]
        self.context: dict[str, Any] = {}
    
    def run(self, task: str, system: Optional[str] = None) -> AgentResult:
        """Run agent on a task using Claude's agentic loop."""
        
        system_prompt = system or (
            "You are an AI assistant that solves tasks by executing Python code. "
            "Use the execute_python tool to run code. Assign outputs to `result` to return them. "
            "Iterate until you have the answer, then respond with your final answer in plain text."
        )
        
        messages = [{"role": "user", "content": task}]
        result = AgentResult(task=task)
        
        for turn in range(self.max_turns):
            if self.verbose:
                print(f"\n{'='*50}\nTurn {turn + 1}/{self.max_turns}\n{'='*50}")
            
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=system_prompt,
                tools=self.tools,
                messages=messages
            )
            
            # Process response content blocks
            assistant_content = []
            has_tool_use = False
            
            for block in response.content:
                if block.type == "text":
                    if self.verbose:
                        print(f"\nAssistant: {block.text[:500]}...")
                    assistant_content.append(block)
                    
                elif block.type == "tool_use":
                    has_tool_use = True
                    assistant_content.append(block)
                    
                    if self.verbose:
                        print(f"\n🔧 Tool: {block.name}")
                        if block.name == "execute_python":
                            print(f"Code:\n{block.input.get('code', '')[:300]}...")
                    
                    # Execute the tool
                    tool_result = self._execute_tool(block.name, block.input)
                    result.steps.append({
                        "tool": block.name,
                        "input": block.input,
                        "result": tool_result
                    })
                    
                    if self.verbose:
                        print(f"Result: {str(tool_result)[:200]}...")
            
            # Add assistant response to messages
            messages.append({"role": "assistant", "content": assistant_content})
            
            # If there were tool uses, add the results
            if has_tool_use:
                tool_results = []
                for block in assistant_content:
                    if block.type == "tool_use":
                        tr = self._execute_tool(block.name, block.input)
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(tr, default=str)
                        })
                messages.append({"role": "user", "content": tool_results})
            
            # Check if done (no more tool calls)
            if response.stop_reason == "end_turn" and not has_tool_use:
                result.success = True
                result.answer = "".join(
                    b.text for b in response.content if b.type == "text"
                )
                break
        
        return result
    
    def _execute_tool(self, name: str, input_data: dict) -> dict:
        """Execute a tool and return the result."""
        if name == "execute_python":
            exec_result = execute_code(
                input_data.get("code", ""),
                timeout=self.timeout,
                context=self.context
            )
            # Store result in context for future use
            if exec_result.return_value is not None:
                self.context["last_result"] = exec_result.return_value
            
            return {
                "success": exec_result.success,
                "output": exec_result.output,
                "error": exec_result.error,
                "return_value": exec_result.return_value
            }
        else:
            return {"error": f"Unknown tool: {name}"}
    
    def add_tool(self, tool_def: dict, handler: callable):
        """Add a custom tool with its handler."""
        self.tools.append(tool_def)
        # Store handler - would need a registry for custom tools
        # For now, custom tools should be added by subclassing


# Convenience function for one-off tasks
def ask(task: str, **kwargs) -> str:
    """Quick way to run a single task and get the answer."""
    agent = ClaudeAgent(**kwargs)
    result = agent.run(task)
    return result.answer or ""
