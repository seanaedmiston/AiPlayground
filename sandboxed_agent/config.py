"""Configuration for the sandboxed agent."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class SandboxMode(Enum):
    """Sandbox execution modes with different security levels."""
    
    # In-process with RestrictedPython (fastest, least isolated)
    RESTRICTED = "restricted"
    
    # Subprocess with resource limits (moderate isolation)
    SUBPROCESS = "subprocess"
    
    # Docker container (strongest isolation, requires Docker)
    DOCKER = "docker"


class LLMProvider(Enum):
    """Supported LLM providers."""
    
    ANTHROPIC = "anthropic"
    OPENAI = "openai"


@dataclass
class SandboxConfig:
    """Configuration for the sandbox environment."""
    
    mode: SandboxMode = SandboxMode.SUBPROCESS
    
    # Resource limits
    timeout_seconds: int = 30
    max_memory_mb: int = 512
    max_output_size: int = 100_000  # characters
    
    # Docker-specific settings
    docker_image: str = "python:3.11-slim"
    docker_network: str = "none"  # Disable network by default
    
    # Allowed modules in restricted mode
    allowed_modules: list[str] = field(default_factory=lambda: [
        "math", "json", "re", "datetime", "collections",
        "itertools", "functools", "operator", "string",
        "random", "statistics", "decimal", "fractions",
    ])
    
    # Working directory for file operations
    working_dir: Optional[str] = None


@dataclass
class AgentConfig:
    """Configuration for the agent."""
    
    # LLM settings
    provider: LLMProvider = LLMProvider.ANTHROPIC
    model: str = "claude-sonnet-4-20250514"
    temperature: float = 0.0
    max_tokens: int = 4096
    
    # Agent behavior
    max_iterations: int = 10
    verbose: bool = True
    
    # Sandbox settings
    sandbox: SandboxConfig = field(default_factory=SandboxConfig)
    
    # System prompt customization
    system_prompt_additions: str = ""
