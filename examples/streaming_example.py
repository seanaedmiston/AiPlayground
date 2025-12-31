#!/usr/bin/env python3
"""
Example with streaming output.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sandboxed_agent.agent import StreamingSandboxedAgent
from sandboxed_agent.config import AgentConfig, SandboxConfig, SandboxMode
from sandboxed_agent.sandbox import SandboxResult


def on_token(token: str):
    """Called for each token from the LLM."""
    print(token, end="", flush=True)


def on_code_start():
    """Called when code execution starts."""
    print("\n\n🔄 Executing code...\n")


def on_code_complete(result: SandboxResult):
    """Called when code execution completes."""
    if result.success:
        print(f"✅ Execution successful ({result.execution_time_ms:.0f}ms)")
    else:
        print(f"❌ Execution failed: {result.error}")
    
    if result.output:
        print(f"Output: {result.output[:500]}")
    
    print("\n")


def main():
    config = AgentConfig(
        sandbox=SandboxConfig(
            mode=SandboxMode.SUBPROCESS,
        ),
        max_iterations=5,
        verbose=False,  # We handle output via callbacks
    )
    
    agent = StreamingSandboxedAgent(config)
    
    print("="*60)
    print("STREAMING AGENT")
    print("="*60 + "\n")
    
    result = agent.run_streaming(
        task="Write a Python function to check if a number is prime, then test it with the first 20 integers.",
        on_token=on_token,
        on_code_start=on_code_start,
        on_code_complete=on_code_complete,
    )
    
    print("\n" + "="*60)
    print(f"Completed in {len(result.steps)} steps")
    print("="*60)


if __name__ == "__main__":
    main()
