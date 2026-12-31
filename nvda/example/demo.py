#!/usr/bin/env python3
"""Example showing how to package the NVDA add-on and inspect its manifest."""
from pathlib import Path

manifest = Path(__file__).resolve().parent.parent / "manifest.ini"
print(manifest.read_text(encoding="utf-8"))
