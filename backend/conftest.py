"""Pytest configuration for backend tests.

Adds the parent directory to sys.path so that 'backend' package imports work
when running pytest from within the backend/ directory.
"""

import sys
from pathlib import Path

# Add the workspace root (parent of backend/) to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
