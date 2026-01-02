"""
Sandbox execution environments for running agent-generated code safely.
"""

import ast
import io
import json
import os
import resource
import signal
import subprocess
import sys
import tempfile
import traceback
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional

from .config import SandboxConfig, SandboxMode


@dataclass
class SandboxResult:
    """Result from executing code in a sandbox."""
    
    success: bool
    output: str = ""
    error: str = ""
    return_value: Any = None
    execution_time_ms: float = 0.0
    
    # Metadata
    files_created: list[str] = field(default_factory=list)
    files_modified: list[str] = field(default_factory=list)
    
    def to_context_string(self) -> str:
        """Format result for inclusion in LLM context."""
        parts = []
        
        if self.success:
            parts.append("✓ Execution successful")
        else:
            parts.append("✗ Execution failed")
        
        if self.output:
            parts.append(f"\n--- Output ---\n{self.output}")
        
        if self.error:
            parts.append(f"\n--- Error ---\n{self.error}")
        
        if self.return_value is not None:
            try:
                val_str = json.dumps(self.return_value, indent=2, default=str)
            except:
                val_str = str(self.return_value)
            parts.append(f"\n--- Return Value ---\n{val_str}")
        
        if self.files_created:
            parts.append(f"\n--- Files Created ---\n" + "\n".join(self.files_created))
        
        parts.append(f"\n[Execution time: {self.execution_time_ms:.1f}ms]")
        
        return "\n".join(parts)


class BaseSandbox(ABC):
    """Abstract base class for sandbox implementations."""
    
    def __init__(self, config: SandboxConfig):
        self.config = config
    
    @abstractmethod
    def execute(self, code: str, context: Optional[dict] = None) -> SandboxResult:
        """Execute code in the sandbox."""
        pass
    
    def validate_code(self, code: str) -> tuple[bool, str]:
        """Validate code syntax before execution."""
        try:
            ast.parse(code)
            return True, ""
        except SyntaxError as e:
            return False, f"Syntax error at line {e.lineno}: {e.msg}"


class RestrictedSandbox(BaseSandbox):
    """
    In-process sandbox using RestrictedPython.
    Fast but provides limited isolation.
    """
    
    def execute(self, code: str, context: Optional[dict] = None) -> SandboxResult:
        import time
        from RestrictedPython import compile_restricted, safe_builtins
        from RestrictedPython.Eval import default_guarded_getiter
        from RestrictedPython.Guards import (
            full_write_guard,
            guarded_iter_unpack_sequence,
            safe_builtins,
        )
        
        start_time = time.time()
        
        # Validate syntax first
        valid, error = self.validate_code(code)
        if not valid:
            return SandboxResult(success=False, error=error)
        
        try:
            # Compile with restrictions
            byte_code = compile_restricted(code, "<sandbox>", "exec")
            
            if byte_code.errors:
                return SandboxResult(
                    success=False,
                    error="\n".join(byte_code.errors)
                )
            
            # Build restricted globals
            restricted_globals = {
                "__builtins__": safe_builtins,
                "_getiter_": default_guarded_getiter,
                "_iter_unpack_sequence_": guarded_iter_unpack_sequence,
                "_write_": full_write_guard,
            }
            
            # Add allowed modules
            for module_name in self.config.allowed_modules:
                try:
                    restricted_globals[module_name] = __import__(module_name)
                except ImportError:
                    pass
            
            # Add context variables
            if context:
                restricted_globals.update(context)
            
            # Capture stdout
            old_stdout = sys.stdout
            sys.stdout = captured_output = io.StringIO()
            
            # Create locals dict to capture return values
            local_vars: dict = {}
            
            try:
                exec(byte_code.code, restricted_globals, local_vars)
                output = captured_output.getvalue()
                
                # Look for a 'result' variable as return value
                return_value = local_vars.get("result")
                
                execution_time = (time.time() - start_time) * 1000
                
                return SandboxResult(
                    success=True,
                    output=output[:self.config.max_output_size],
                    return_value=return_value,
                    execution_time_ms=execution_time
                )
                
            finally:
                sys.stdout = old_stdout
                
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            return SandboxResult(
                success=False,
                error=f"{type(e).__name__}: {str(e)}",
                execution_time_ms=execution_time
            )


class SubprocessSandbox(BaseSandbox):
    """
    Subprocess-based sandbox with resource limits.
    Provides process isolation without requiring Docker.
    """
    
    def execute(self, code: str, context: Optional[dict] = None) -> SandboxResult:
        import time
        
        start_time = time.time()
        
        # Validate syntax first
        valid, error = self.validate_code(code)
        if not valid:
            return SandboxResult(success=False, error=error)
        
        # Create a wrapper script that handles context and result capture
        wrapper_code = self._create_wrapper(code, context)
        
        # Write to temp file
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".py",
            delete=False
        ) as f:
            f.write(wrapper_code)
            script_path = f.name
        
        try:
            # Run in subprocess with resource limits
            result = subprocess.run(
                [
                    sys.executable,
                    "-u",  # Unbuffered output
                    script_path
                ],
                capture_output=True,
                text=True,
                timeout=self.config.timeout_seconds,
                cwd=self.config.working_dir,
                env=self._get_restricted_env()
            )
            
            execution_time = (time.time() - start_time) * 1000
            
            # Parse structured output
            stdout = result.stdout
            stderr = result.stderr
            
            # Try to extract return value from output
            return_value = None
            if "<<<RESULT>>>" in stdout:
                parts = stdout.split("<<<RESULT>>>")
                stdout = parts[0]
                try:
                    return_value = json.loads(parts[1].strip())
                except:
                    pass
            
            return SandboxResult(
                success=result.returncode == 0,
                output=stdout[:self.config.max_output_size],
                error=stderr[:self.config.max_output_size] if stderr else "",
                return_value=return_value,
                execution_time_ms=execution_time
            )
            
        except subprocess.TimeoutExpired:
            execution_time = (time.time() - start_time) * 1000
            return SandboxResult(
                success=False,
                error=f"Execution timed out after {self.config.timeout_seconds} seconds",
                execution_time_ms=execution_time
            )
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            return SandboxResult(
                success=False,
                error=f"{type(e).__name__}: {str(e)}",
                execution_time_ms=execution_time
            )
        finally:
            # Cleanup temp file
            try:
                os.unlink(script_path)
            except:
                pass
    
    def _create_wrapper(self, code: str, context: Optional[dict]) -> str:
        """Create a wrapper script that handles context and result capture."""
        context_json = json.dumps(context or {})
        
        return f'''
import json
import sys
import resource

# Set resource limits
resource.setrlimit(resource.RLIMIT_AS, ({self.config.max_memory_mb * 1024 * 1024}, {self.config.max_memory_mb * 1024 * 1024}))
resource.setrlimit(resource.RLIMIT_CPU, ({self.config.timeout_seconds}, {self.config.timeout_seconds}))

# Load context
_context = json.loads({repr(context_json)})
globals().update(_context)

# User code
result = None
try:
{self._indent_code(code, 4)}
except Exception as e:
    import traceback
    print(traceback.format_exc(), file=sys.stderr)
    sys.exit(1)

# Output result marker
if result is not None:
    print("<<<RESULT>>>")
    print(json.dumps(result, default=str))
'''
    
    def _indent_code(self, code: str, spaces: int) -> str:
        """Indent code block by specified spaces."""
        indent = " " * spaces
        return "\n".join(indent + line for line in code.split("\n"))
    
    def _get_restricted_env(self) -> dict:
        """Get a restricted environment for subprocess."""
        env = os.environ.copy()
        # Remove potentially sensitive environment variables
        sensitive_vars = [
            "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY",
            "OPENAI_API_KEY", "ANTHROPIC_API_KEY",
            "DATABASE_URL", "SECRET_KEY"
        ]
        for var in sensitive_vars:
            env.pop(var, None)
        return env


class DockerSandbox(BaseSandbox):
    """
    Docker-based sandbox for maximum isolation.
    Requires Docker to be installed and running.
    """
    
    def execute(self, code: str, context: Optional[dict] = None) -> SandboxResult:
        import time
        
        try:
            import docker
        except ImportError:
            return SandboxResult(
                success=False,
                error="Docker package not installed. Run: pip install docker"
            )
        
        start_time = time.time()
        
        # Validate syntax first
        valid, error = self.validate_code(code)
        if not valid:
            return SandboxResult(success=False, error=error)
        
        try:
            client = docker.from_env()
        except Exception as e:
            return SandboxResult(
                success=False,
                error=f"Failed to connect to Docker: {e}"
            )
        
        # Create the execution script
        script = self._create_docker_script(code, context)
        
        try:
            # Run in container
            container = client.containers.run(
                self.config.docker_image,
                command=["python", "-c", script],
                detach=True,
                network_mode=self.config.docker_network,
                mem_limit=f"{self.config.max_memory_mb}m",
                cpu_period=100000,
                cpu_quota=50000,  # 50% CPU
                read_only=True,
                remove=False
            )
            
            # Wait for completion
            result = container.wait(timeout=self.config.timeout_seconds)
            logs = container.logs(stdout=True, stderr=True).decode()
            
            # Cleanup
            container.remove()
            
            execution_time = (time.time() - start_time) * 1000
            
            # Parse output
            return_value = None
            stdout = logs
            if "<<<RESULT>>>" in stdout:
                parts = stdout.split("<<<RESULT>>>")
                stdout = parts[0]
                try:
                    return_value = json.loads(parts[1].strip())
                except:
                    pass
            
            return SandboxResult(
                success=result["StatusCode"] == 0,
                output=stdout[:self.config.max_output_size],
                return_value=return_value,
                execution_time_ms=execution_time
            )
            
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            return SandboxResult(
                success=False,
                error=f"{type(e).__name__}: {str(e)}",
                execution_time_ms=execution_time
            )
    
    def _create_docker_script(self, code: str, context: Optional[dict]) -> str:
        """Create script for Docker execution."""
        context_json = json.dumps(context or {})
        
        return f'''
import json
import sys

_context = json.loads({repr(context_json)})
globals().update(_context)

result = None
try:
    exec({repr(code)})
except Exception as e:
    import traceback
    print(traceback.format_exc(), file=sys.stderr)
    sys.exit(1)

if result is not None:
    print("<<<RESULT>>>")
    print(json.dumps(result, default=str))
'''


class Sandbox:
    """
    Factory class for creating sandbox instances.
    """
    
    def __init__(self, config: Optional[SandboxConfig] = None):
        self.config = config or SandboxConfig()
        self._sandbox = self._create_sandbox()
    
    def _create_sandbox(self) -> BaseSandbox:
        """Create the appropriate sandbox based on config."""
        if self.config.mode == SandboxMode.RESTRICTED:
            return RestrictedSandbox(self.config)
        elif self.config.mode == SandboxMode.SUBPROCESS:
            return SubprocessSandbox(self.config)
        elif self.config.mode == SandboxMode.DOCKER:
            return DockerSandbox(self.config)
        else:
            raise ValueError(f"Unknown sandbox mode: {self.config.mode}")
    
    def execute(self, code: str, context: Optional[dict] = None) -> SandboxResult:
        """Execute code in the configured sandbox."""
        return self._sandbox.execute(code, context)
    
    def validate(self, code: str) -> tuple[bool, str]:
        """Validate code syntax."""
        return self._sandbox.validate_code(code)
