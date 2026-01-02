# Sandboxed Code Execution Agent

An agent architecture that generates and executes Python code in a sandbox instead of using direct MCP (Model Context Protocol) tool calls. This approach gives the agent more flexibility while maintaining safety through sandboxed execution.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                         USER TASK                           │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      SANDBOXED AGENT                        │
│  ┌───────────────────────────────────────────────────────┐  │
│  │                    LLM (Claude/GPT)                   │  │
│  │                                                       │  │
│  │  • Receives task + context                            │  │
│  │  • Generates Python code to accomplish task           │  │
│  │  • Iterates based on execution results                │  │
│  └───────────────────────────────────────────────────────┘  │
│                              │                              │
│                              ▼                              │
│  ┌───────────────────────────────────────────────────────┐  │
│  │                   CODE EXTRACTOR                      │  │
│  │                                                       │  │
│  │  • Parses LLM response for code blocks                │  │
│  │  • Validates Python syntax                            │  │
│  └───────────────────────────────────────────────────────┘  │
│                              │                              │
│                              ▼                              │
│  ┌───────────────────────────────────────────────────────┐  │
│  │                      SANDBOX                          │  │
│  │                                                       │  │
│  │  Modes:                                               │  │
│  │  • RestrictedPython (in-process, fast)                │  │
│  │  • Subprocess (isolated, resource-limited)            │  │
│  │  • Docker (maximum isolation)                         │  │
│  │                                                       │  │
│  │  Features:                                            │  │
│  │  • Timeout enforcement                                │  │
│  │  • Memory limits                                      │  │
│  │  • Output capture                                     │  │
│  │  • Return value extraction                            │  │
│  └───────────────────────────────────────────────────────┘  │
│                              │                              │
│                              ▼                              │
│  ┌───────────────────────────────────────────────────────┐  │
│  │                   CAPABILITIES                        │  │
│  │                                                       │  │
│  │  Optional pre-built functions:                        │  │
│  │  • File operations (read/write)                       │  │
│  │  • HTTP requests                                      │  │
│  │  • Database queries                                   │  │
│  │  • Shell commands (restricted)                        │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      EXECUTION RESULT                       │
│  • Output (stdout)                                          │
│  • Return value (via `result` variable)                     │
│  • Error messages                                           │
│  • Execution metadata                                       │
└─────────────────────────────────────────────────────────────┘
```

## Why Sandboxed Code Execution?

### Advantages over Direct Tool Calls

1. **Flexibility**: The agent can write any code logic, not just call predefined tools
2. **Composability**: Complex operations can be done in a single code block
3. **Debugging**: Code is transparent and can be reviewed before/after execution
4. **Iteration**: Agent can refine code based on error messages
5. **Reusability**: Agent can define functions and reuse them across steps

### Safety Considerations

- **Sandboxed execution**: Code runs in isolated environments with resource limits
- **Configurable restrictions**: Choose between speed and isolation
- **Capability-based access**: Explicitly grant access to external resources
- **Timeout enforcement**: Prevent infinite loops and runaway processes

## Installation

```bash
pip install -r requirements.txt
```

### Optional Dependencies

```bash
# For Docker sandbox mode
pip install docker

# For RestrictedPython sandbox mode  
pip install RestrictedPython

# For rich terminal output
pip install rich
```

## Quick Start

```python
from sandboxed_agent import SandboxedAgent, AgentConfig
from sandboxed_agent.config import SandboxMode, SandboxConfig

# Create agent
config = AgentConfig(
    sandbox=SandboxConfig(mode=SandboxMode.SUBPROCESS),
    max_iterations=5,
    verbose=True,
)
agent = SandboxedAgent(config)

# Run a task
result = agent.run("Calculate the first 20 prime numbers")

print(f"Success: {result.success}")
print(f"Answer: {result.final_answer}")
```

## Sandbox Modes

### 1. Subprocess Mode (Default)

Runs code in a separate Python process with resource limits.

```python
SandboxConfig(
    mode=SandboxMode.SUBPROCESS,
    timeout_seconds=30,
    max_memory_mb=512,
)
```

**Pros**: Good isolation, no extra dependencies, works everywhere
**Cons**: Process startup overhead

### 2. Restricted Mode

Uses RestrictedPython for in-process execution with restricted builtins.

```python
SandboxConfig(
    mode=SandboxMode.RESTRICTED,
    allowed_modules=["math", "json", "re"],
)
```

**Pros**: Very fast, fine-grained control
**Cons**: Less isolation, requires RestrictedPython

### 3. Docker Mode

Runs code in a Docker container for maximum isolation.

```python
SandboxConfig(
    mode=SandboxMode.DOCKER,
    docker_image="python:3.11-slim",
    docker_network="none",
)
```

**Pros**: Strong isolation, full environment control
**Cons**: Requires Docker, higher overhead

## Adding Capabilities

Capabilities extend what the agent can do by injecting safe functions into the sandbox:

```python
from sandboxed_agent.capabilities import (
    CapabilityManager,
    create_file_capability,
    create_http_capability,
)

# Set up capabilities
capabilities = CapabilityManager()
capabilities.add(create_file_capability(
    working_dir="/tmp/agent_files",
    allowed_extensions=[".json", ".txt"]
))
capabilities.add(create_http_capability(
    allowed_domains=["api.github.com"]
))

# Configure agent
config = AgentConfig(
    system_prompt_additions=capabilities.get_prompt_additions()
)
agent = SandboxedAgent(config)
agent.context.update(capabilities.get_context())
```

### Built-in Capabilities

- **File Operations**: `read_file()`, `write_file()`, `list_files()`
- **HTTP Requests**: `http_get()`, `http_post()` with domain restrictions
- **Database**: `db_query()`, `db_schema()` for SQLite
- **Shell Commands**: `run_command()` with allowlisted commands

## Examples

See the `examples/` directory:

- `basic_usage.py` - Simple agent usage
- `with_capabilities.py` - Using file and HTTP capabilities
- `streaming_example.py` - Streaming output with callbacks
- `multi_step_task.py` - Complex task requiring iteration
- `custom_sandbox.py` - Different sandbox configurations

## Configuration Reference

### AgentConfig

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `provider` | `LLMProvider` | `ANTHROPIC` | LLM provider (ANTHROPIC or OPENAI) |
| `model` | `str` | `claude-sonnet-4-20250514` | Model to use |
| `temperature` | `float` | `0.0` | Generation temperature |
| `max_tokens` | `int` | `4096` | Max tokens per response |
| `max_iterations` | `int` | `10` | Max agent iterations |
| `verbose` | `bool` | `True` | Print execution details |
| `sandbox` | `SandboxConfig` | `SandboxConfig()` | Sandbox configuration |

### SandboxConfig

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `mode` | `SandboxMode` | `SUBPROCESS` | Execution mode |
| `timeout_seconds` | `int` | `30` | Execution timeout |
| `max_memory_mb` | `int` | `512` | Memory limit |
| `max_output_size` | `int` | `100000` | Max output characters |
| `allowed_modules` | `list[str]` | Standard library subset | Modules for restricted mode |
| `working_dir` | `str` | `None` | Working directory for file ops |

## How It Works

1. **Task Submission**: User provides a task description
2. **Code Generation**: LLM generates Python code to accomplish the task
3. **Code Extraction**: Agent extracts code blocks from the response
4. **Sandbox Execution**: Code runs in the configured sandbox
5. **Result Processing**: Output, errors, and return values are captured
6. **Iteration**: Results are fed back to the LLM for next steps
7. **Completion**: Agent detects task completion or reaches iteration limit

## Comparison with MCP Tool Calls

| Aspect | MCP Tools | Sandboxed Code |
|--------|-----------|----------------|
| Flexibility | Fixed tool set | Arbitrary code |
| Safety | Tool-level permissions | Sandbox isolation |
| Complexity | Simple calls | Complex logic possible |
| Debugging | Tool logs | Full code visibility |
| Setup | Define tools | Configure sandbox |
| Composability | Call multiple tools | Single code block |

## Security Notes

1. **Never disable sandbox**: Always use some form of sandboxing in production
2. **Review capabilities**: Only add capabilities the agent actually needs
3. **Monitor resources**: Set appropriate timeouts and memory limits
4. **Audit logs**: Keep logs of executed code for review
5. **Network isolation**: Use `docker_network="none"` unless network is required

## License

MIT
