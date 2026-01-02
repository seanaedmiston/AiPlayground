# Claude Agent

**Minimal agentic code execution using Claude's native tool_use.**

This is a dramatically simplified alternative to the `sandboxed_agent` package. Instead of manually parsing code blocks from Claude's text responses, it leverages Claude's built-in `tool_use` feature for a cleaner, more reliable agent loop.

## Code Reduction

| Component | sandboxed_agent | claude_agent | Reduction |
|-----------|-----------------|--------------|-----------|
| agent.py  | 378 lines       | ~200 lines   | ~47% |
| sandbox.py| 448 lines       | ~90 lines    | ~80% |
| config.py | 73 lines        | 0 (inline)   | 100% |
| prompts.py| 77 lines        | 0 (inline)   | 100% |
| capabilities.py | 303 lines | 0 (use tools)| 100% |
| **Total** | **~1279 lines** | **~290 lines**| **~77%** |

## Key Differences

### sandboxed_agent approach:
1. Send task to Claude
2. Claude writes code in markdown
3. Regex extract code blocks from response
4. Execute code in sandbox
5. Format results and add to conversation
6. Repeat until "task complete" phrase detected

### claude_agent approach:
1. Send task to Claude with `execute_python` tool defined
2. Claude calls the tool directly with structured input
3. Execute and return structured result
4. Claude continues or finishes (stop_reason="end_turn")

## Installation

```bash
pip install anthropic
```

## Usage

### Quick one-liner

```python
from claude_agent import ask

answer = ask("Calculate the 50th Fibonacci number")
print(answer)
```

### Full agent control

```python
from claude_agent import ClaudeAgent

agent = ClaudeAgent(
    max_turns=5,
    verbose=True
)

result = agent.run("Analyze this data and find patterns")
print(f"Success: {result.success}")
print(f"Answer: {result.answer}")
```

### Just the sandbox

```python
from claude_agent import sandbox_run

result = sandbox_run("""
import math
result = [math.sqrt(i) for i in range(1, 11)]
""")

print(result.value)  # [1.0, 1.414..., ...]
```

### Custom tools

```python
from claude_agent import ClaudeAgent
from claude_agent.agent import EXECUTE_CODE_TOOL

class MyAgent(ClaudeAgent):
    def __init__(self, **kwargs):
        my_tool = {
            "name": "my_tool",
            "description": "Does something custom",
            "input_schema": {...}
        }
        super().__init__(tools=[EXECUTE_CODE_TOOL, my_tool], **kwargs)
    
    def _execute_tool(self, name, input_data):
        if name == "my_tool":
            return {"result": "custom logic here"}
        return super()._execute_tool(name, input_data)
```

## API

### ClaudeAgent

```python
ClaudeAgent(
    model="claude-sonnet-4-20250514",  # Claude model to use
    max_turns=10,                # Max agent loop iterations
    timeout=30,                  # Code execution timeout (seconds)
    verbose=True,                # Print debug output
    api_key=None,                # Anthropic API key (or use ANTHROPIC_API_KEY env)
    tools=None,                  # Custom tools (defaults to execute_python)
)
```

### sandbox_run

```python
sandbox_run(
    code,                        # Python code to execute
    timeout=30,                  # Execution timeout
    context=None,                # Variables to inject
    memory_mb=512,               # Memory limit
)
```

## Why This Approach?

1. **Reliability**: No regex parsing of markdown - Claude's tool calls are structured JSON
2. **Simplicity**: Claude handles the agent loop natively via stop_reason
3. **Flexibility**: Easy to add custom tools alongside code execution
4. **Maintainability**: ~77% less code to maintain
