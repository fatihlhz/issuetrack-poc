#!/usr/bin/env python3
"""Run the app on 0.0.0.0:8000 (contract)."""

import os
import sys

_REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _REPO_ROOT)

import uvicorn  # noqa: E402

from app.main import create_app  # noqa: E402

DB_PATH = os.environ.get("IT_DB_PATH", os.path.join(_REPO_ROOT, "data", "issuetrack.db"))

app = create_app(DB_PATH)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
