#!/usr/bin/env python3
"""Portable 5.42.96 reviewer entry point; installation never starts an LLM call."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))
from reviewer96.launcher import main
if __name__ == '__main__':
    raise SystemExit(main())
