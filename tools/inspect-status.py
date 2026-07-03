#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bazaar_filemanager_icons_core import BazaarError, directory_status  # noqa: E402


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} DIRECTORY", file=sys.stderr)
        return 2
    try:
        statuses = directory_status(sys.argv[1])
    except BazaarError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for path, emblem in sorted(statuses.items()):
        print(f"{emblem}\t{path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
