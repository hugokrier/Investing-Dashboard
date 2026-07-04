#!/usr/bin/env python3
"""
Value Investor — local investment dashboard
===========================================
Launch:  python app.py
API:     http://localhost:8000
Docs:    http://localhost:8000/docs
"""

from __future__ import annotations

import sys
import webbrowser
from pathlib import Path

# Ensure project root is on sys.path when run directly
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import uvicorn

from backend.main import create_app

app = create_app()


def main() -> None:
    url = "http://localhost:8000/docs"
    print(f"Starting Value Investor API at {url}")
    webbrowser.open(url)
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)


if __name__ == "__main__":
    main()
