"""Tests for the agent module (mocked, no API calls)."""

import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from claude_agent.agent import execute_code, ExecutionResult, AgentResult


class TestExecuteCode:
    """Tests for the execute_code function."""
    
    def test_simple_code(self):
        result = execute_code("print('test')")
        assert result.success
        assert "test" in result.output
    
    def test_with_result(self):
        result = execute_code("result = [1, 2, 3]")
        assert result.success
        assert result.return_value == [1, 2, 3]
    
    def test_with_context(self):
        result = execute_code("result = data * 2", context={"data": 5})
        assert result.success
        assert result.return_value == 10
    
    def test_error_handling(self):
        result = execute_code("raise ValueError('oops')")
        assert not result.success
        assert "ValueError" in result.error


class TestAgentResult:
    """Tests for AgentResult dataclass."""
    
    def test_default_values(self):
        r = AgentResult(task="test")
        assert r.task == "test"
        assert not r.success
        assert r.answer is None
        assert r.steps == []
    
    def test_with_values(self):
        r = AgentResult(
            task="test",
            success=True,
            answer="done",
            steps=[{"tool": "x", "result": {}}]
        )
        assert r.success
        assert r.answer == "done"
        assert len(r.steps) == 1


class TestExecutionResult:
    """Tests for ExecutionResult dataclass."""
    
    def test_success(self):
        r = ExecutionResult(success=True, output="ok", return_value=42)
        assert r.success
        assert r.return_value == 42
    
    def test_failure(self):
        r = ExecutionResult(success=False, error="failed")
        assert not r.success
        assert r.error == "failed"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
