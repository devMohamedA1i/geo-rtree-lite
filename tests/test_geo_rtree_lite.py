import json

from geo_rtree_lite import RTree
from geo_rtree_lite.cli import main

ITEMS = [{"id": f"r{i}", "bbox": [i * 2, i, i * 2 + 1, i + 1]} for i in range(20)]


def test_bulk_search_and_nearest():
    tree = RTree.bulk_load(ITEMS, max_entries=4)
    assert tree.count() == 20
    hits = tree.search((0, 0, 5, 5))
    assert set(hits) == {"r0", "r1", "r2"}
    assert tree.nearest(10, 5)["id"] == "r5"


def test_insert_and_search():
    tree = RTree(max_entries=4)
    for item in ITEMS[:10]:
        tree.insert(item["id"], item["bbox"])
    assert tree.count() == 10
    assert "r3" in tree.search((6, 3, 7, 4))


def test_cli(capsys):
    assert main(["--search", "0,0,2,2", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["hits"] == ["a", "c"]
