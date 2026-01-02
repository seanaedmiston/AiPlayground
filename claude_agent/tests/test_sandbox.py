"""Tests for the sandbox module."""

import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from claude_agent.sandbox import run, Result


class TestSandbox:
    """Core sandbox functionality tests."""
    
    def test_simple_execution(self):
        result = run("print('Hello')")
        assert result.success
        assert "Hello" in result.output
    
    def test_return_value(self):
        result = run("result = {'a': 1, 'b': 2}")
        assert result.success
        assert result.value == {"a": 1, "b": 2}
    
    def test_context_injection(self):
        result = run("result = x + y", context={"x": 10, "y": 20})
        assert result.success
        assert result.value == 30
    
    def test_math_operations(self):
        result = run("""
import math
result = round(math.pi, 4)
""")
        assert result.success
        assert result.value == 3.1416
    
    def test_syntax_error(self):
        result = run("def bad(")  # Incomplete syntax
        assert not result.success
        assert "SyntaxError" in result.error
    
    def test_runtime_error(self):
        result = run("x = 1 / 0")
        assert not result.success
        assert "ZeroDivisionError" in result.error
    
    def test_timeout(self):
        result = run("import time; time.sleep(10)", timeout=1)
        assert not result.success
        assert "Timeout" in result.error
    
    def test_complex_return(self):
        result = run("""
data = list(range(10))
result = {
    "data": data,
    "sum": sum(data),
    "len": len(data)
}
""")
        assert result.success
        assert result.value["sum"] == 45
        assert result.value["len"] == 10


class TestResult:
    """Tests for Result dataclass."""
    
    def test_success_str(self):
        r = Result(success=True, output="test", value=42)
        s = str(r)
        assert "Success" in s
        assert "42" in s
    
    def test_failure_str(self):
        r = Result(success=False, error="boom")
        s = str(r)
        assert "Failed" in s
        assert "boom" in s


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
