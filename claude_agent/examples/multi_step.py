#!/usr/bin/env python3
"""Multi-step task example."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from claude_agent import ClaudeAgent


def main():
    agent = ClaudeAgent(
        max_turns=10,
        timeout=60,
        verbose=True
    )
    
    task = """
    Perform data analysis:
    1. Generate 100 random points (x, y) where y = 2*x + noise (noise: -10 to 10)
    2. Calculate mean, median, std dev for both x and y
    3. Compute correlation coefficient
    4. Find line of best fit
    5. Calculate R-squared
    Return all results in a structured format.
    """
    
    result = agent.run(task)
    
    print("\n" + "="*50)
    print("ANALYSIS COMPLETE")
    print("="*50)
    print(f"Success: {result.success}")
    print(f"Steps: {len(result.steps)}")
    
    for i, step in enumerate(result.steps, 1):
        status = "✅" if step["result"].get("success") else "❌"
        print(f"  Step {i}: {status}")


if __name__ == "__main__":
    main()
