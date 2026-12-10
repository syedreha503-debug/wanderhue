#!/usr/bin/env python3
"""Merge the partial places files from parallel generator chunks into
src/data/places.json, enforcing the size budget (see
generate_places.py): shorten facts to 70 chars first, then drop the
last place of each country until the file fits (~25 KB), keeping at
least 3 places per country.

Usage: python3 merge_places.py /tmp/places_part0.json /tmp/places_part1.json ...
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_places import COUNTRIES, MAX_BYTES, dump, short  # noqa: E402


def main():
    out = {}
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as f:
            out.update(json.load(f))

    blob = dump(out)
    if len(blob.encode("utf-8")) > MAX_BYTES:
        for data in out.values():
            for p in data:
                if p.get("f"):
                    p["f"] = short(p["f"], 70)
                if p.get("d"):
                    p["d"] = short(p["d"], 40)
        blob = dump(out)
    while len(blob.encode("utf-8")) > MAX_BYTES:
        trimmed = False
        for data in out.values():
            if len(data) > 3:
                data.pop()
                trimmed = True
        if not trimmed:
            break
        blob = dump(out)

    target = os.path.expanduser(
        "~/workspace/wanderhue/src/data/places.json")
    with open(target, "w", encoding="utf-8") as f:
        f.write(blob)
    size = len(blob.encode("utf-8"))
    total = sum(len(v) for v in out.values())
    with_facts = sum(1 for data in out.values() for p in data if p.get("f"))
    missing = [c for c, _ in COUNTRIES if c not in out]
    print(f"MERGED {target}: {size} bytes, {len(out)} countries, "
          f"{total} places ({with_facts} with facts)")
    print("countries:", ", ".join(sorted(out)))
    if missing:
        print("missing (<3 places or failed):", ", ".join(missing))
    per_country = {c: len(v) for c, v in sorted(out.items())}
    print("places per country:", per_country)


if __name__ == "__main__":
    main()
