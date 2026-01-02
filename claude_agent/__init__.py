"""
Claude Agent - Minimal agentic code execution with Claude.

This package uses Claude's native tool_use for a dramatically simpler
agent implementation compared to manually parsing code blocks.

Usage:
    from claude_agent import ClaudeAgent, ask
    
    # Quick one-liner
    answer = ask("Calculate the 50th Fibonacci number")
    
    # Full agent control
    agent = ClaudeAgent(verbose=True)
    result = agent.run("Analyze this data and find patterns")
"""

from .agent import ClaudeAgent, AgentResult, ExecutionResult, ask
from .sandbox import run as sandbox_run, Result as SandboxResult

__all__ = [
    "ClaudeAgent",
    "AgentResult", 
    "ExecutionResult",
    "ask",
    "sandbox_run",
    "SandboxResult",
]
__version__ = "0.1.0"
