"""
Pre-built capability modules that can be injected into the sandbox context.

These provide the agent with specific abilities while maintaining sandbox safety.
"""

import json
from dataclasses import dataclass
from typing import Any, Callable, Optional


@dataclass
class Capability:
    """A capability that can be added to the sandbox context."""
    name: str
    description: str
    context: dict[str, Any]
    prompt_addition: str


def create_file_capability(
    working_dir: str,
    allowed_extensions: Optional[list[str]] = None
) -> Capability:
    """
    Create a file handling capability.
    
    Provides safe file read/write functions to the sandbox.
    """
    import os
    
    allowed_extensions = allowed_extensions or [".txt", ".json", ".csv", ".md"]
    
    def safe_read_file(filename: str) -> str:
        """Read a file from the working directory."""
        if not any(filename.endswith(ext) for ext in allowed_extensions):
            raise ValueError(f"File type not allowed. Allowed: {allowed_extensions}")
        
        filepath = os.path.join(working_dir, filename)
        # Prevent directory traversal
        if not os.path.abspath(filepath).startswith(os.path.abspath(working_dir)):
            raise ValueError("Access denied: path outside working directory")
        
        with open(filepath, "r") as f:
            return f.read()
    
    def safe_write_file(filename: str, content: str) -> str:
        """Write a file to the working directory."""
        if not any(filename.endswith(ext) for ext in allowed_extensions):
            raise ValueError(f"File type not allowed. Allowed: {allowed_extensions}")
        
        filepath = os.path.join(working_dir, filename)
        if not os.path.abspath(filepath).startswith(os.path.abspath(working_dir)):
            raise ValueError("Access denied: path outside working directory")
        
        with open(filepath, "w") as f:
            f.write(content)
        return f"File written: {filename}"
    
    def safe_list_files() -> list[str]:
        """List files in the working directory."""
        return [
            f for f in os.listdir(working_dir)
            if any(f.endswith(ext) for ext in allowed_extensions)
        ]
    
    return Capability(
        name="file_operations",
        description="Read and write files in the working directory",
        context={
            "read_file": safe_read_file,
            "write_file": safe_write_file,
            "list_files": safe_list_files,
        },
        prompt_addition=f"""
## File Operations

You have access to file operations in the working directory:

- `read_file(filename: str) -> str`: Read file contents
- `write_file(filename: str, content: str) -> str`: Write content to file
- `list_files() -> list[str]`: List available files

Allowed file types: {allowed_extensions}
"""
    )


def create_http_capability(
    allowed_domains: Optional[list[str]] = None,
    timeout: int = 10
) -> Capability:
    """
    Create an HTTP request capability.
    
    Provides safe HTTP functions with domain restrictions.
    """
    import urllib.parse
    
    def is_allowed_url(url: str) -> bool:
        if allowed_domains is None:
            return True
        parsed = urllib.parse.urlparse(url)
        return any(
            parsed.netloc == domain or parsed.netloc.endswith(f".{domain}")
            for domain in allowed_domains
        )
    
    def safe_get(url: str, headers: Optional[dict] = None) -> dict:
        """Make a GET request."""
        import requests
        
        if not is_allowed_url(url):
            raise ValueError(f"Domain not allowed. Allowed: {allowed_domains}")
        
        response = requests.get(url, headers=headers, timeout=timeout)
        return {
            "status_code": response.status_code,
            "headers": dict(response.headers),
            "text": response.text[:50000],  # Limit response size
            "json": response.json() if response.headers.get("content-type", "").startswith("application/json") else None
        }
    
    def safe_post(url: str, data: Any = None, json_data: Any = None, headers: Optional[dict] = None) -> dict:
        """Make a POST request."""
        import requests
        
        if not is_allowed_url(url):
            raise ValueError(f"Domain not allowed. Allowed: {allowed_domains}")
        
        response = requests.post(
            url,
            data=data,
            json=json_data,
            headers=headers,
            timeout=timeout
        )
        return {
            "status_code": response.status_code,
            "headers": dict(response.headers),
            "text": response.text[:50000],
        }
    
    domain_info = f"Allowed domains: {allowed_domains}" if allowed_domains else "All domains allowed"
    
    return Capability(
        name="http_requests",
        description="Make HTTP requests to external APIs",
        context={
            "http_get": safe_get,
            "http_post": safe_post,
        },
        prompt_addition=f"""
## HTTP Requests

You can make HTTP requests:

- `http_get(url: str, headers: dict = None) -> dict`: GET request
- `http_post(url: str, data=None, json_data=None, headers=None) -> dict`: POST request

Response format: {{"status_code": int, "headers": dict, "text": str, "json": dict|None}}

{domain_info}
"""
    )


def create_database_capability(
    db_path: str,
    read_only: bool = True
) -> Capability:
    """
    Create a SQLite database capability.
    """
    import sqlite3
    
    def query(sql: str, params: tuple = ()) -> list[dict]:
        """Execute a SQL query and return results."""
        if not read_only and any(
            keyword in sql.upper()
            for keyword in ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE"]
        ):
            raise ValueError("Write operations not allowed in read-only mode")
        
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()
    
    def get_schema() -> list[dict]:
        """Get database schema information."""
        return query(
            "SELECT name, sql FROM sqlite_master WHERE type='table'"
        )
    
    return Capability(
        name="database",
        description="Query SQLite database",
        context={
            "db_query": query,
            "db_schema": get_schema,
        },
        prompt_addition=f"""
## Database Access

You can query a SQLite database:

- `db_query(sql: str, params: tuple = ()) -> list[dict]`: Execute SQL query
- `db_schema() -> list[dict]`: Get table schemas

{"Read-only mode: write operations are disabled" if read_only else "Write operations are enabled"}
"""
    )


def create_shell_capability(
    allowed_commands: list[str],
    working_dir: str,
    timeout: int = 30
) -> Capability:
    """
    Create a restricted shell command capability.
    
    Only allows pre-approved commands.
    """
    import subprocess
    import shlex
    
    def run_command(command: str) -> dict:
        """Run a shell command if it's in the allowed list."""
        parts = shlex.split(command)
        if not parts:
            raise ValueError("Empty command")
        
        cmd_name = parts[0]
        if cmd_name not in allowed_commands:
            raise ValueError(
                f"Command '{cmd_name}' not allowed. "
                f"Allowed commands: {allowed_commands}"
            )
        
        result = subprocess.run(
            parts,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=working_dir
        )
        
        return {
            "returncode": result.returncode,
            "stdout": result.stdout[:50000],
            "stderr": result.stderr[:10000],
        }
    
    return Capability(
        name="shell",
        description="Run allowed shell commands",
        context={
            "run_command": run_command,
        },
        prompt_addition=f"""
## Shell Commands

You can run specific shell commands:

- `run_command(command: str) -> dict`: Run a shell command

Allowed commands: {allowed_commands}

Response format: {{"returncode": int, "stdout": str, "stderr": str}}
"""
    )


class CapabilityManager:
    """Manages capabilities for a sandboxed agent."""
    
    def __init__(self):
        self.capabilities: list[Capability] = []
    
    def add(self, capability: Capability) -> "CapabilityManager":
        """Add a capability."""
        self.capabilities.append(capability)
        return self
    
    def get_context(self) -> dict[str, Any]:
        """Get combined context from all capabilities."""
        context = {}
        for cap in self.capabilities:
            context.update(cap.context)
        return context
    
    def get_prompt_additions(self) -> str:
        """Get combined prompt additions from all capabilities."""
        return "\n".join(cap.prompt_addition for cap in self.capabilities)
