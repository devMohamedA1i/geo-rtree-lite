# geo-rtree-lite

Pure-Python R-Tree bounding-box spatial index for overlapping rectangles and map features, with STR bulk-loading. A Python package for geospatial geometry, spatial indexing, and routing that runs locally, with a test suite designed to pass completely offline.

## Problem

Rectangular features overlap arbitrarily — quadtrees waste space. R-Trees group by bounding boxes with node splits, bulk-loaded via sort-tile-recursive.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Bulk-load and search demo items:

```bash
geo-rtree-lite --search 0,0,5,5 --json
```

3. Nearest feature:

```bash
geo-rtree-lite --near 4,4 --json
```

## Architecture

Bulk loading sorts tiles STR-style into leaves then packs internal nodes bottom-up. Inserts descend by least bbox enlargement and split overflowing leaves; searches prune disjoint subtrees.

## Usage

```python
from geo_rtree_lite import RTree

tree = RTree.bulk_load(items)
print(tree.search((0, 0, 5, 5)))
```

CLI flags: `--items PATH`, `--search minx,miny,maxx,maxy`, `--near x,y`, and `--json`.

## License

Apache-2.0. See [LICENSE](LICENSE).
