#!/usr/bin/env python3
"""
Basic usage example for the sandboxed agent.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sandboxed_agent import SandboxedAgent, AgentConfig
from sandboxed_agent.config import SandboxMode, SandboxConfig


def main():
    # Create agent with default configuration
    config = AgentConfig(
        # Use subprocess sandbox (doesn't require Docker)
        sandbox=SandboxConfig(
            mode=SandboxMode.SUBPROCESS,
            timeout_seconds=30,
        ),
        max_iterations=5,
        verbose=True,
    )
    
    agent = SandboxedAgent(config)
    
    # Run a simple task
    result = agent.run(
        "Calculate the first 10 Fibonacci numbers and return them as a list."
    )
    
    print("\n" + "="*60)
    print("FINAL RESULT")
    print("="*60)
    print(f"Success: {result.success}")
    print(f"Steps taken: {len(result.steps)}")
    print(f"Final answer:\n{result.final_answer}")


if __name__ == "__main__":
    main()
