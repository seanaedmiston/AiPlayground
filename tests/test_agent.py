"""Tests for the agent module."""

import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sandboxed_agent.agent import SandboxedAgent
from sandboxed_agent.config import AgentConfig, SandboxConfig, SandboxMode


class TestCodeExtraction:
    """Tests for code block extraction."""
    
    @pytest.fixture
    def agent(self):
        config = AgentConfig(
            sandbox=SandboxConfig(mode=SandboxMode.SUBPROCESS)
        )
        # Don't initialize LLM client for these tests
        agent = object.__new__(SandboxedAgent)
        agent.config = config
        return agent
    
    def test_extract_python_block(self, agent):
        text = '''
Here's some code:

```python
x = 1 + 2
print(x)
```
'''
        blocks = agent._extract_code_blocks(text)
        assert len(blocks) == 1
        assert "x = 1 + 2" in blocks[0]
    
    def test_extract_plain_block(self, agent):
        text = '''
```
y = 42
```
'''
        blocks = agent._extract_code_blocks(text)
        assert len(blocks) == 1
        assert "y = 42" in blocks[0]
    
    def test_extract_multiple_blocks(self, agent):
        text = '''
First block:
```python
x = 1
```

Second block:
```python
y = 2
```
'''
        blocks = agent._extract_code_blocks(text)
        assert len(blocks) == 2
    
    def test_no_blocks(self, agent):
        text = "Just some regular text without any code."
        blocks = agent._extract_code_blocks(text)
        assert len(blocks) == 0


class TestTaskCompletion:
    """Tests for task completion detection."""
    
    @pytest.fixture
    def agent(self):
        agent = object.__new__(SandboxedAgent)
        agent.config = AgentConfig()
        return agent
    
    def test_completion_phrase(self, agent):
        assert agent._is_task_complete(
            "The task is complete. Here's the summary.",
            None
        )
    
    def test_final_answer_phrase(self, agent):
        assert agent._is_task_complete(
            "Here is the final answer: 42",
            None
        )
    
    def test_no_completion(self, agent):
        assert not agent._is_task_complete(
            "Let me try a different approach.",
            None
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
