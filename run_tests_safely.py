import pathlib
import os
import sys

# Monkeypatch Path.stat to ignore PermissionError on .DS_Store
original_stat = pathlib.Path.stat

def patched_stat(self, *args, **kwargs):
    try:
        return original_stat(self, *args, **kwargs)
    except PermissionError:
        # Return a dummy stat result for files we don't have permission to see
        # This prevents pytest from crashing during directory scanning
        return os.stat_result((0, 0, 0, 0, 0, 0, 0, 0, 0, 0))

pathlib.Path.stat = patched_stat

import pytest

if __name__ == "__main__":
    # Ensure current directory is in path for imports
    sys.path.insert(0, os.getcwd())
    # Run pytest on the tests directory
    sys.exit(pytest.main(["tests"] + sys.argv[1:]))
