#!/usr/bin/env python3
"""
Example using capabilities to extend agent functionality.
"""

import os
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sandboxed_agent import SandboxedAgent, AgentConfig
from sandboxed_agent.config import SandboxMode, SandboxConfig
from sandboxed_agent.capabilities import (
    CapabilityManager,
    create_file_capability,
    create_http_capability,
)


def main():
    # Create a temporary working directory for files
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create some sample files
        with open(os.path.join(tmpdir, "data.json"), "w") as f:
            f.write('{"users": [{"name": "Alice", "age": 30}, {"name": "Bob", "age": 25}]}')
        
        # Set up capabilities
        capabilities = CapabilityManager()
        capabilities.add(create_file_capability(
            working_dir=tmpdir,
            allowed_extensions=[".json", ".txt", ".csv"]
        ))
        capabilities.add(create_http_capability(
            allowed_domains=["api.github.com", "httpbin.org"],
            timeout=10
        ))
        
        # Configure agent with capabilities
        config = AgentConfig(
            sandbox=SandboxConfig(
                mode=SandboxMode.SUBPROCESS,
                timeout_seconds=30,
                working_dir=tmpdir,
            ),
            max_iterations=5,
            verbose=True,
            system_prompt_additions=capabilities.get_prompt_additions()
        )
        
        agent = SandboxedAgent(config)
        
        # Inject capability context
        agent.context.update(capabilities.get_context())
        
        # Run a task that uses capabilities
        result = agent.run(
            "Read the data.json file, calculate the average age of users, "
            "and write a summary to summary.txt"
        )
        
        print("\n" + "="*60)
        print("FINAL RESULT")
        print("="*60)
        print(f"Success: {result.success}")
        
        # Check if summary was created
        summary_path = os.path.join(tmpdir, "summary.txt")
        if os.path.exists(summary_path):
            print("\nGenerated summary.txt:")
            with open(summary_path) as f:
                print(f.read())


if __name__ == "__main__":
    main()
