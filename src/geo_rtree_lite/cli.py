"""CLI for geo-rtree-lite."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import RTree


def build_parser():
    p = argparse.ArgumentParser(prog="geo-rtree-lite", description="R-Tree spatial index demo.")
    p.add_argument(
        "--items",
        type=Path,
        default=None,
        help="JSON [{id, bbox: [minx,miny,maxx,maxy]}] (demo if omitted)",
    )
    p.add_argument("--search", default="0,0,5,5", help="minx,miny,maxx,maxy")
    p.add_argument("--near", default=None, help="x,y nearest query")
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.items:
            items = json.loads(args.items.read_text(encoding="utf-8"))
        else:
            items = [
                {"id": "a", "bbox": [0, 0, 1, 1]},
                {"id": "b", "bbox": [5, 5, 6, 6]},
                {"id": "c", "bbox": [2, 2, 3, 3]},
            ]
        tree = RTree.bulk_load(items)
        bbox = [float(v) for v in args.search.split(",")]
        result = {"hits": tree.search(bbox), "count": tree.count()}
        if args.near:
            x_text, _, y_text = args.near.partition(",")
            result["nearest"] = tree.nearest(float(x_text), float(y_text))
        print(json.dumps(result, indent=2) if args.json else result)
        return 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
