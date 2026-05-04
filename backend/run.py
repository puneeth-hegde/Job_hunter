"""Convenience entry point for running the backend from the backend/ directory.

This adds the repository root to sys.path so `backend.main` can be imported
even when the current working directory is `backend/`.
"""

from pathlib import Path
import sys

import uvicorn


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(repo_root))
    uvicorn.run("backend.main:app", reload=True, port=3000, host="127.0.0.1")