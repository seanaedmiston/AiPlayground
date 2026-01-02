"""
Minimal subprocess sandbox for code execution.

Extracted from agent.py for standalone use.
"""

import json
import subprocess
import sys
import tempfile
import os
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class Result:
    """Code execution result."""
    success: bool
    output: str = ""
    error: str = ""
    value: Any = None
    
    def __str__(self) -> str:
        if self.success:
            s = f"✓ Success\n"
            if self.output:
                s += f"Output: {self.output}\n"
            if self.value is not None:
                s += f"Value: {json.dumps(self.value, default=str)}\n"
        else:
            s = f"✗ Failed: {self.error}\n"
        return s


def run(
    code: str,
    timeout: int = 30,
    context: Optional[dict] = None,
    memory_mb: int = 512
) -> Result:
    """
    Execute Python code in an isolated subprocess.
    
    Args:
        code: Python code to execute
        timeout: Max execution time in seconds
        context: Variables to inject into the execution context
        memory_mb: Memory limit in MB
    
    Returns:
        Result with success status, output, and return value
    """
    ctx_json = json.dumps(context or {})
    
    wrapper = f'''
import json, sys, resource

# Memory limit
resource.setrlimit(resource.RLIMIT_AS, ({memory_mb * 1024 * 1024}, {memory_mb * 1024 * 1024}))

# Inject context
globals().update(json.loads({repr(ctx_json)}))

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
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        stdout, value = proc.stdout, None
        if "<<<RESULT>>>" in stdout:
            stdout, raw = stdout.split("<<<RESULT>>>", 1)
            try:
                value = json.loads(raw.strip())
            except:
                pass
        
        return Result(
            success=proc.returncode == 0,
            output=stdout.strip(),
            error=proc.stderr.strip() if proc.stderr else "",
            value=value
        )
    
    except subprocess.TimeoutExpired:
        return Result(success=False, error=f"Timeout after {timeout}s")
    except Exception as e:
        return Result(success=False, error=str(e))
    finally:
        try:
            os.unlink(script)
        except:
            pass


# Alias for convenience
execute = run
