#!/usr/bin/env python3
"""
Braille Accessibility Agent
============================
Main entry point for the accessibility conversion agent.

Usage:
    python main.py convert input.pdf --output ./output
    python main.py analyze input.png
    python main.py setup
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.cli import main

if __name__ == '__main__':
    main()

