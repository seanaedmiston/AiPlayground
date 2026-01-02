#!/usr/bin/env python3
"""Example using just the sandbox without the agent."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from claude_agent import sandbox_run


def main():
    print("="*50)
    print("Simple execution")
    print("="*50)
    
    result = sandbox_run("""
import math
values = [math.sqrt(i) for i in range(1, 11)]
result = {"values": values, "sum": sum(values)}
print(f"Calculated {len(values)} square roots")
""")
    print(result)
    
    print("="*50)
    print("With context injection")
    print("="*50)
    
    result = sandbox_run(
        "result = x * y + z",
        context={"x": 10, "y": 20, "z": 5}
    )
    print(result)
    
    print("="*50)
    print("Error handling")
    print("="*50)
    
    result = sandbox_run("x = 1 / 0")
    print(result)
    
    print("="*50)
    print("Timeout handling")
    print("="*50)
    
    result = sandbox_run("""
import time
time.sleep(10)
""", timeout=2)
    print(result)


if __name__ == "__main__":
    main()
