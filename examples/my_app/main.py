"""Start the application: ``python main.py`` (``--help`` for options)."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
# Make the application packages and its bundled libraries importable.
sys.path[:0] = [str(APP_DIR), str(APP_DIR / "lib")]

from core.app import run  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--page", help="page to open first (default: from data/config.json)")
    parser.add_argument("--frames", type=int, help="quit after this many frames (for testing)")
    parser.add_argument("-v", "--verbose", action="store_true", help="show debug messages")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO)
    return run(APP_DIR, max_frames=args.frames, start_page=args.page)


if __name__ == "__main__":
    raise SystemExit(main())
