#!/usr/bin/env python3
"""Mark sizes in or out of stock in a catalogue.json, and say what changed.

Usage:
  python3 set_stock.py FILE out ITEM [ITEM ...]   mark sizes out of stock
  python3 set_stock.py FILE in  ITEM [ITEM ...]   mark sizes back in stock
  python3 set_stock.py FILE copy-from OTHER.json  copy in_stock from OTHER for every size it lists
  python3 set_stock.py FILE find TEXT             list products whose name or slug contains TEXT
  python3 set_stock.py FILE out-list              list everything currently out of stock

copy-from applies the stock flags in another file (for example an edited
additions.json) to FILE. It only touches sizes that OTHER lists, matched by slug,
size and type, so products that aren't in OTHER are left alone.

An ITEM is SLUG:SIZE, for example sabaya:50 or white-musk:6 (the size in ml).
A product with only one size can be given as just SLUG. If the same size exists
as two types, add the type: SLUG:SIZE:TYPE, for example sabaya:6:roller.
FILE is edited in place. Only in_stock values change. Standard library only.
"""
import json
import sys


def label(p, v):
    return f"{p['name']} ({p['brand']}) {v['size_ml']} ml {v['type']}"


def find_variant(products, item):
    parts = item.split(":")
    slug = parts[0]
    size = int(parts[1]) if len(parts) > 1 and parts[1] else None
    vtype = parts[2] if len(parts) > 2 else None
    product = next((p for p in products if p["slug"] == slug), None)
    if product is None:
        raise SystemExit(f"No product with slug '{slug}'. Try: find {slug.split('-')[0]}")
    matches = [v for v in product["variants"]
               if (size is None or v["size_ml"] == size) and (vtype is None or v["type"] == vtype)]
    sizes = ", ".join(f"{v['size_ml']}:{v['type']}" for v in product["variants"])
    if not matches:
        raise SystemExit(f"'{item}' matches no size. {slug} has: {sizes}")
    if len(matches) > 1:
        raise SystemExit(f"'{item}' is ambiguous. {slug} has: {sizes}. Give the size, like {slug}:{matches[0]['size_ml']}")
    return product, matches[0]


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    path, cmd, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    with open(path) as f:
        data = json.load(f)
    products = data["products"]

    if cmd == "find":
        text = " ".join(args).lower()
        for p in products:
            if text in p["slug"] or text in p["name"].lower():
                for v in p["variants"]:
                    state = "in stock" if v["in_stock"] else "OUT of stock"
                    print(f"{p['slug']}:{v['size_ml']}  {label(p, v)}  {state}")
        return

    if cmd == "copy-from":
        if len(args) != 1:
            sys.exit(__doc__)
        with open(args[0]) as f:
            other = json.load(f)
        by_key = {(p["slug"], v["size_ml"], v["type"]): (p, v) for p in products for v in p["variants"]}
        changed = same = 0
        missing = []
        for op in other["products"]:
            for ov in op["variants"]:
                hit = by_key.get((op["slug"], ov["size_ml"], ov["type"]))
                if hit is None:
                    missing.append(f"{op['slug']}:{ov['size_ml']}")
                    continue
                p, v = hit
                if v["in_stock"] == ov["in_stock"]:
                    same += 1
                else:
                    v["in_stock"] = ov["in_stock"]
                    changed += 1
                    print(f"{'IN STOCK' if ov['in_stock'] else 'OUT'}  {label(p, v)}")
        for m in missing:
            print(f"not in {path}: {m}")
        with open(path, "w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        print(f"{changed} changed, {same} already matched, {len(missing)} not found")
        return

    if cmd == "out-list":
        n = 0
        for p in products:
            for v in p["variants"]:
                if not v["in_stock"]:
                    print(f"{p['slug']}:{v['size_ml']}  {label(p, v)}")
                    n += 1
        print(f"{n} sizes out of stock")
        return

    if cmd not in ("out", "in") or not args:
        sys.exit(__doc__)
    want = cmd == "in"
    targets = [find_variant(products, item) for item in args]  # check every item before changing any
    for p, v in targets:
        if v["in_stock"] == want:
            print(f"no change   {label(p, v)} is already {'in' if want else 'out of'} stock")
        else:
            v["in_stock"] = want
            print(f"{'IN STOCK' if want else 'OUT'}  {label(p, v)}")
    with open(path, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    main()
