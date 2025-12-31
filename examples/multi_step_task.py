#!/usr/bin/env python3
"""
Example of a multi-step task requiring iteration.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sandboxed_agent import SandboxedAgent, AgentConfig
from sandboxed_agent.config import SandboxMode, SandboxConfig


def main():
    config = AgentConfig(
        sandbox=SandboxConfig(
            mode=SandboxMode.SUBPROCESS,
            timeout_seconds=60,
        ),
        max_iterations=10,
        verbose=True,
    )
    
    agent = SandboxedAgent(config)
    
    # Complex multi-step task
    task = """
    Perform the following data analysis:
    1. Generate a dataset of 100 random points (x, y) where x is between 0-100 
       and y = 2*x + random_noise (noise between -10 and 10)
    2. Calculate the mean, median, and standard deviation of both x and y
    3. Compute the correlation coefficient between x and y
    4. Find the line of best fit using least squares regression
    5. Calculate the R-squared value
    6. Return all results in a structured format
    """
    
    result = agent.run(task)
    
    print("\n" + "="*60)
    print("ANALYSIS COMPLETE")
    print("="*60)
    print(f"Success: {result.success}")
    print(f"Steps taken: {len(result.steps)}")
    
    # Show step summary
    for i, step in enumerate(result.steps, 1):
        status = "✅" if step.result and step.result.success else "❌" if step.result else "💭"
        print(f"  Step {i}: {status} {'(code executed)' if step.code else '(no code)'}")


if __name__ == "__main__":
    main()
