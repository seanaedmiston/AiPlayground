#!/usr/bin/env python3
"""Basic usage - demonstrates the minimal API."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from claude_agent import ClaudeAgent, ask


def main():
    # Method 1: One-liner for quick tasks
    print("="*50)
    print("Quick ask() function")
    print("="*50)
    # answer = ask("What is 2^100?", verbose=False)
    # print(f"Answer: {answer}")
    
    # Method 2: Full agent for more control
    print("\n" + "="*50)
    print("Full agent with verbose output")
    print("="*50)
    
    agent = ClaudeAgent(
        max_turns=5,
        verbose=True
    )
    
    result = agent.run(
        "Calculate the first 10 Fibonacci numbers and return them as a list."
    )
    
    print("\n" + "="*50)
    print("RESULT")
    print("="*50)
    print(f"Success: {result.success}")
    print(f"Steps: {len(result.steps)}")
    print(f"Answer: {result.answer}")


if __name__ == "__main__":
    main()
