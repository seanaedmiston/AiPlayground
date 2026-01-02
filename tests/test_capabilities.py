"""Tests for the capabilities module."""

import pytest
import tempfile
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sandboxed_agent.capabilities import (
    CapabilityManager,
    create_file_capability,
)


class TestFileCapability:
    """Tests for file capability."""
    
    @pytest.fixture
    def temp_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a test file
            with open(os.path.join(tmpdir, "test.txt"), "w") as f:
                f.write("Hello, World!")
            yield tmpdir
    
    def test_read_file(self, temp_dir):
        cap = create_file_capability(temp_dir)
        read_file = cap.context["read_file"]
        
        content = read_file("test.txt")
        assert content == "Hello, World!"
    
    def test_write_file(self, temp_dir):
        cap = create_file_capability(temp_dir)
        write_file = cap.context["write_file"]
        
        write_file("new.txt", "New content")
        
        with open(os.path.join(temp_dir, "new.txt")) as f:
            assert f.read() == "New content"
    
    def test_list_files(self, temp_dir):
        cap = create_file_capability(temp_dir)
        list_files = cap.context["list_files"]
        
        files = list_files()
        assert "test.txt" in files
    
    def test_blocked_extension(self, temp_dir):
        cap = create_file_capability(temp_dir, allowed_extensions=[".json"])
        read_file = cap.context["read_file"]
        
        with pytest.raises(ValueError, match="not allowed"):
            read_file("test.txt")
    
    def test_path_traversal_blocked(self, temp_dir):
        cap = create_file_capability(temp_dir)
        read_file = cap.context["read_file"]
        
        with pytest.raises(ValueError, match="outside working directory"):
            read_file("../../../etc/passwd.txt")


class TestCapabilityManager:
    """Tests for capability manager."""
    
    def test_add_capabilities(self):
        manager = CapabilityManager()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            file_cap = create_file_capability(tmpdir)
            manager.add(file_cap)
            
            context = manager.get_context()
            assert "read_file" in context
            assert "write_file" in context
    
    def test_prompt_additions(self):
        manager = CapabilityManager()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            file_cap = create_file_capability(tmpdir)
            manager.add(file_cap)
            
            prompt = manager.get_prompt_additions()
            assert "read_file" in prompt
            assert "File Operations" in prompt


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
