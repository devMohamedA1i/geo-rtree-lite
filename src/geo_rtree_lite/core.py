"""Pure-Python R-Tree bounding-box spatial index (STR bulk build)."""

from __future__ import annotations

import math


class _Node:
    __slots__ = ("entries", "children", "is_leaf")

    def __init__(self, is_leaf):
        self.entries = []  # leaf: (id, minx, miny, maxx, maxy); internal: (child, bbox)
        self.children = []
        self.is_leaf = is_leaf


def relate(a_minx, a_miny, a_maxx, a_maxy, b_minx, b_miny, b_maxx, b_maxy):
    if a_maxx < b_minx or b_maxx < a_minx or a_maxy < b_miny or b_maxy < a_miny:
        return "disjoint"
    return "intersects"


def _bbox_of(entries):
    minx = (
        min(e[1] if len(e) > 1 else e[1][0] for e in entries)
        if entries and isinstance(entries[0][1], tuple)
        else None
    )
    return minx


def _entry_bbox(entry, is_leaf):
    if is_leaf:
        _id, minx, miny, maxx, maxy = entry
        return (minx, miny, maxx, maxy)
    return entry[1]


def _union(boxes):
    return (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


def _area(box):
    return max(0.0, box[2] - box[0]) * max(0.0, box[3] - box[1])


def _dist_to_bbox(x, y, box):
    dx = max(box[0] - x, 0.0, x - box[2])
    dy = max(box[1] - y, 0.0, y - box[3])
    return math.hypot(dx, dy)


class RTree:
    def __init__(self, max_entries=8):
        if max_entries < 4:
            raise ValueError("max_entries must be at least 4")
        self.max_entries = int(max_entries)
        self.root = _Node(is_leaf=True)
        self._items = {}

    @classmethod
    def bulk_load(cls, items, max_entries=8):
        """items: [{id, bbox: (minx,miny,maxx,maxy)}] via sort-tile-recursive."""
        tree = cls(max_entries=max_entries)
        entries = []
        for item in items or []:
            bbox = tuple(float(v) for v in item["bbox"])
            entries.append((item["id"], *bbox))
            tree._items[item["id"]] = bbox
        if not entries:
            return tree
        tree.root = tree._bulk(entries)
        return tree

    def _bulk(self, entries):
        if len(entries) <= self.max_entries:
            node = _Node(is_leaf=True)
            node.entries = list(entries)
            return node
        per_level = int(math.ceil(math.sqrt(math.ceil(len(entries) / self.max_entries))))
        slices = per_level * self.max_entries
        entries_sorted = sorted(entries, key=lambda e: (e[1] + e[3], e[2] + e[4]))
        strips = [entries_sorted[i : i + slices] for i in range(0, len(entries_sorted), slices)]
        children = []
        for strip in strips:
            strip_sorted = sorted(strip, key=lambda e: (e[2] + e[4], e[1] + e[3]))
            for i in range(0, len(strip_sorted), self.max_entries):
                chunk = strip_sorted[i : i + self.max_entries]
                if chunk:
                    children.append(
                        self._bulk(chunk) if len(chunk) > self.max_entries else self._leaf(chunk)
                    )
        node = _Node(is_leaf=False)
        node.children = children
        node.entries = [
            (
                child,
                _union([_entry_bbox(e, child.is_leaf) for e in child.entries])
                if child.is_leaf
                else _union([e[1] for e in child.entries]),
            )
            for child in children
        ]
        return node

    def _leaf(self, entries):
        node = _Node(is_leaf=True)
        node.entries = list(entries)
        return node

    def insert(self, item_id, bbox):
        bbox = tuple(float(v) for v in bbox)
        self._items[item_id] = bbox
        # simple insert: descend choosing least enlargement, split on overflow
        if self.root.is_leaf:
            self.root.entries.append((item_id, *bbox))
            if len(self.root.entries) > self.max_entries:
                self.root = self._split_root(self.root)
            return
        self._insert(self.root, (item_id, *bbox))

    def _choose_leaf(self, node, entry):
        entry_box = _entry_bbox(entry, True)
        best_child, best_cost = None, None
        for child_ref, child_box in [
            (
                c,
                _union([_entry_bbox(e, c.is_leaf) for e in c.entries])
                if c.is_leaf
                else _union([e[1] for e in c.entries]),
            )
            for c in node.children
        ]:
            enlargement = _area(_union([child_box, entry_box])) - _area(child_box)
            if best_cost is None or enlargement < best_cost:
                best_cost, best_child = enlargement, child_ref
        return best_child

    def _insert(self, node, entry):
        if node.is_leaf:
            node.entries.append(entry)
            return
        child = self._choose_leaf(node, entry)
        if child.is_leaf:
            child.entries.append(entry)
            if len(child.entries) > self.max_entries:
                self._split_child(node, child)
        else:
            self._insert(child, entry)

    def _split_root(self, leaf):
        entries = list(leaf.entries)
        mid = len(entries) // 2
        left, right = self._leaf(entries[:mid]), self._leaf(entries[mid:])
        root = _Node(is_leaf=False)
        root.children = [left, right]
        root.entries = [
            (left, _union([_entry_bbox(e, True) for e in left.entries])),
            (right, _union([_entry_bbox(e, True) for e in right.entries])),
        ]
        return root

    def _split_child(self, parent, child):
        entries = list(child.entries)
        mid = len(entries) // 2
        left, right = self._leaf(entries[:mid]), self._leaf(entries[mid:])
        idx = parent.children.index(child)
        parent.children[idx : idx + 1] = [left, right]
        parent.entries = [
            (
                c,
                _union([_entry_bbox(e, True) for e in c.entries])
                if c.is_leaf
                else _union([e[1] for e in c.entries]),
            )
            for c in parent.children
        ]

    def search(self, bbox):
        minx, miny, maxx, maxy = (float(v) for v in bbox)
        hits = []

        def visit(node):
            if node.is_leaf:
                for entry in node.entries:
                    box = _entry_bbox(entry, True)
                    if relate(minx, miny, maxx, maxy, *box) == "intersects":
                        hits.append(entry[0])
                return
            for child, child_box in node.entries:
                if relate(minx, miny, maxx, maxy, *child_box) == "intersects":
                    visit(child)

        visit(self.root)
        return sorted(hits, key=str)

    def nearest(self, x, y):
        best_id, best_dist = None, math.inf
        for item_id, bbox in self._items.items():
            dist = _dist_to_bbox(float(x), float(y), bbox)
            if dist < best_dist:
                best_id, best_dist = item_id, dist
        return {"id": best_id, "distance": best_dist} if best_id else None

    def count(self):
        return len(self._items)
