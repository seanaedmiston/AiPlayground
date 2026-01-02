#!/usr/bin/env python3
"""
Example of using a custom sandbox configuration.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sandboxed_agent import Sandbox, SandboxResult
from sandboxed_agent.config import SandboxConfig, SandboxMode


def main():
    # Example 1: Restricted sandbox (in-process, fast but limited)
    print("="*60)
    print("RESTRICTED SANDBOX (in-process)")
    print("="*60)
    
    try:
        restricted_sandbox = Sandbox(SandboxConfig(
            mode=SandboxMode.RESTRICTED,
            allowed_modules=["math", "json", "random"],
        ))
        
        result = restricted_sandbox.execute("""
import math
import random

# Calculate some values
values = [random.random() * 100 for _ in range(10)]
result = {
    "mean": sum(values) / len(values),
    "sqrt_mean": math.sqrt(sum(values) / len(values)),
    "max": max(values),
    "min": min(values),
}
print(f"Calculated stats for {len(values)} values")
""")
        
        print(result.to_context_string())
    except ImportError as e:
        print(f"RestrictedPython not installed: {e}")
        print("Run: pip install RestrictedPython")
    
    # Example 2: Subprocess sandbox (isolated, no extra deps)
    print("\n" + "="*60)
    print("SUBPROCESS SANDBOX (process isolation)")
    print("="*60)
    
    subprocess_sandbox = Sandbox(SandboxConfig(
        mode=SandboxMode.SUBPROCESS,
        timeout_seconds=10,
        max_memory_mb=256,
    ))
    
    result = subprocess_sandbox.execute("""
# This runs in a separate process with resource limits
import os
import sys

print(f"Python version: {sys.version}")
print(f"Process ID: {os.getpid()}")

# Calculate something
data = list(range(1, 101))
result = {
    "sum": sum(data),
    "product_first_10": 1,
}

product = 1
for i in range(1, 11):
    product *= i
result["product_first_10"] = product

print(f"Sum of 1-100: {result['sum']}")
print(f"10!: {result['product_first_10']}")
""")
    
    print(result.to_context_string())
    
    # Example 3: Test error handling
    print("\n" + "="*60)
    print("ERROR HANDLING")
    print("="*60)
    
    result = subprocess_sandbox.execute("""
# This will raise an error
x = 1 / 0
""")
    
    print(result.to_context_string())
    
    # Example 4: Test timeout
    print("\n" + "="*60)
    print("TIMEOUT HANDLING")
    print("="*60)
    
    short_timeout_sandbox = Sandbox(SandboxConfig(
        mode=SandboxMode.SUBPROCESS,
        timeout_seconds=2,
    ))
    
    result = short_timeout_sandbox.execute("""
import time
# This will timeout
time.sleep(10)
print("Should not reach here")
""")
    
    print(result.to_context_string())


if __name__ == "__main__":
    main()
