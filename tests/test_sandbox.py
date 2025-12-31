"""Tests for the sandbox execution module."""

import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sandboxed_agent.sandbox import Sandbox, SandboxResult
from sandboxed_agent.config import SandboxConfig, SandboxMode


class TestSandboxResult:
    """Tests for SandboxResult."""
    
    def test_success_result(self):
        result = SandboxResult(
            success=True,
            output="Hello, World!",
            return_value=42,
            execution_time_ms=10.5
        )
        assert result.success
        assert "Hello, World!" in result.to_context_string()
        assert "42" in result.to_context_string()
    
    def test_failure_result(self):
        result = SandboxResult(
            success=False,
            error="ZeroDivisionError: division by zero",
            execution_time_ms=5.0
        )
        assert not result.success
        assert "ZeroDivisionError" in result.to_context_string()


class TestSubprocessSandbox:
    """Tests for subprocess sandbox execution."""
    
    @pytest.fixture
    def sandbox(self):
        return Sandbox(SandboxConfig(
            mode=SandboxMode.SUBPROCESS,
            timeout_seconds=10,
        ))
    
    def test_simple_execution(self, sandbox):
        result = sandbox.execute("print('Hello, World!')")
        assert result.success
        assert "Hello, World!" in result.output
    
    def test_return_value(self, sandbox):
        result = sandbox.execute("""
result = {"sum": 1 + 2 + 3, "product": 1 * 2 * 3}
""")
        assert result.success
        assert result.return_value == {"sum": 6, "product": 6}
    
    def test_context_injection(self, sandbox):
        result = sandbox.execute("""
result = x + y
""", context={"x": 10, "y": 20})
        assert result.success
        assert result.return_value == 30
    
    def test_syntax_error(self, sandbox):
        result = sandbox.execute("this is not valid python")
        assert not result.success
        assert "Syntax error" in result.error
    
    def test_runtime_error(self, sandbox):
        result = sandbox.execute("x = 1 / 0")
        assert not result.success
        assert "ZeroDivisionError" in result.error
    
    def test_timeout(self):
        sandbox = Sandbox(SandboxConfig(
            mode=SandboxMode.SUBPROCESS,
            timeout_seconds=1,
        ))
        result = sandbox.execute("""
import time
time.sleep(10)
""")
        assert not result.success
        assert "timed out" in result.error.lower()
    
    def test_imports(self, sandbox):
        result = sandbox.execute("""
import math
import json
result = {"pi": math.pi, "e": math.e}
""")
        assert result.success
        assert "pi" in result.return_value


class TestCodeValidation:
    """Tests for code validation."""
    
    @pytest.fixture
    def sandbox(self):
        return Sandbox(SandboxConfig(mode=SandboxMode.SUBPROCESS))
    
    def test_valid_code(self, sandbox):
        valid, error = sandbox.validate("x = 1 + 2")
        assert valid
        assert error == ""
    
    def test_invalid_code(self, sandbox):
        valid, error = sandbox.validate("x = ")
        assert not valid
        assert "Syntax error" in error


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
