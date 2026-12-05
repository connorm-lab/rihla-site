#!/usr/bin/env python3
"""Add new products to a catalogue.json without touching existing stock or prices.

Usage: python3 catalogue/merge_catalogue.py LIVE.json ADDITIONS.json MERGED.json

LIVE.json is the current file (download it from the bucket first, so any stock
changes made since the repo copy was saved are kept). ADDITIONS.json has the same
format. For each addition:
  - a collection whose id is new is added; existing collections are left alone
  - a product whose slug is new is added
  - for an existing product, only sizes (type + size_ml) it doesn't have yet are added
Everything already in LIVE.json, including every in_stock value, is kept as it is.
"""
import json
import sys


def merge(live, add):
    have_c = {c["id"] for c in live.get("collections", [])}
    for c in add.get("collections", []):
        if c["id"] not in have_c:
            live.setdefault("collections", []).append(c)
    by_slug = {p["slug"]: p for p in live["products"]}
    for p in add["products"]:
        cur = by_slug.get(p["slug"])
        if cur is None:
            live["products"].append(p)
            by_slug[p["slug"]] = p
            continue
        sizes = {(v["type"], v["size_ml"]) for v in cur["variants"]}
        for v in p["variants"]:
            if (v["type"], v["size_ml"]) not in sizes:
                cur["variants"].append(v)
        cur["variants"].sort(key=lambda v: v["size_ml"])
    live["products"].sort(key=lambda p: p["name"])
    return live


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    live_path, add_path, out_path = sys.argv[1:]
    with open(live_path) as f:
        live = json.load(f)
    with open(add_path) as f:
        add = json.load(f)
    merged = merge(live, add)
    with open(out_path, "w") as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"{len(merged['products'])} products, "
          f"{sum(len(p['variants']) for p in merged['products'])} sizes -> {out_path}")


if __name__ == "__main__":
    main()
