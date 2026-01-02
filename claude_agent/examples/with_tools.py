#!/usr/bin/env python3
"""Example with custom tools."""

import sys
import os
import tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from claude_agent import ClaudeAgent


# Define custom file tools
READ_FILE_TOOL = {
    "name": "read_file",
    "description": "Read contents of a file",
    "input_schema": {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "File path to read"}
        },
        "required": ["path"]
    }
}

WRITE_FILE_TOOL = {
    "name": "write_file",
    "description": "Write content to a file",
    "input_schema": {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "File path"},
            "content": {"type": "string", "description": "Content to write"}
        },
        "required": ["path", "content"]
    }
}


class FileAgent(ClaudeAgent):
    """Agent with file handling capabilities."""
    
    def __init__(self, working_dir: str, **kwargs):
        # Add file tools to the default execute_python tool
        from claude_agent.agent import EXECUTE_CODE_TOOL
        tools = [EXECUTE_CODE_TOOL, READ_FILE_TOOL, WRITE_FILE_TOOL]
        super().__init__(tools=tools, **kwargs)
        self.working_dir = working_dir
    
    def _execute_tool(self, name: str, input_data: dict) -> dict:
        if name == "read_file":
            try:
                path = os.path.join(self.working_dir, input_data["path"])
                with open(path) as f:
                    return {"content": f.read()}
            except Exception as e:
                return {"error": str(e)}
        
        elif name == "write_file":
            try:
                path = os.path.join(self.working_dir, input_data["path"])
                with open(path, "w") as f:
                    f.write(input_data["content"])
                return {"success": True, "path": path}
            except Exception as e:
                return {"error": str(e)}
        
        # Default to parent class for execute_python
        return super()._execute_tool(name, input_data)


def main():
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create sample file
        with open(os.path.join(tmpdir, "data.json"), "w") as f:
            f.write('{"users": [{"name": "Alice", "age": 30}, {"name": "Bob", "age": 25}]}')
        
        agent = FileAgent(working_dir=tmpdir, verbose=True)
        
        result = agent.run(
            "Read data.json, calculate average age, write summary to summary.txt"
        )
        
        print("\n" + "="*50)
        print(f"Success: {result.success}")
        
        summary_path = os.path.join(tmpdir, "summary.txt")
        if os.path.exists(summary_path):
            print("\nGenerated summary.txt:")
            with open(summary_path) as f:
                print(f.read())


if __name__ == "__main__":
    main()
