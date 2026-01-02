"""
Sandboxed Code Execution Agent

An agent architecture that generates and executes code in a sandbox
instead of using direct MCP tool calls.
"""

from .agent import SandboxedAgent
from .sandbox import Sandbox, SandboxResult
from .config import AgentConfig

__all__ = ["SandboxedAgent", "Sandbox", "SandboxResult", "AgentConfig"]
__version__ = "0.1.0"
