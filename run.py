#!/usr/bin/env python3
"""Run from any directory, without installing a package or downloading anything."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

if __name__ == "__main__":
    if sys.version_info[:3] != (3, 12, 16):
        print("NOTE: reference runtime is CPython 3.12.16; this run uses " + sys.version.split()[0], file=sys.stderr)
    from bondengine.cli import main
    raise SystemExit(main(ROOT))
