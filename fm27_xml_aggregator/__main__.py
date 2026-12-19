from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import AggregationError, build


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Aggregate FM27 Editor XML exports into one XML trial."
    )
    parser.add_argument("manifest", type=Path, help="JSON manifest for the merge")
    parser.add_argument(
        "--overwrite", action="store_true", help="Replace an existing output and report"
    )
    args = parser.parse_args()
    try:
        report = build(args.manifest, overwrite=args.overwrite)
    except (AggregationError, OSError, ValueError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
