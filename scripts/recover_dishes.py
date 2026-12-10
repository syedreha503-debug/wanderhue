#!/usr/bin/env python3
"""One-off recovery: rebuild dishes-full.json from TOP40 + embedded +
all SPARQL checkpoints (the previous run's merge bug dropped 35
countries from the file; the checkpoint files still hold their dishes).

After this, gen_dishes_full.py (merge fixed) is the tool for top-ups.
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_dishes_full import (TOP40, resolve_dish_image, dish_desc,
                             DATA, OUT, SP_DIR)

EMBEDDED = json.load(open(os.path.join(DATA, "dishes.json")))


def main():
    countries = json.load(open(os.path.join(DATA, "countries.json")))
    # TOP40 with images (same as gen_dishes_full main).
    jobs = [(c, n, d) for c, ds in TOP40.items() for n, d in ds]
    print(f"resolving {len(jobs)} hand-curated images…", flush=True)
    resolved = {}
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(resolve_dish_image, n): (c, n, d)
                for c, n, d in jobs}
        for fut in as_completed(futs):
            c, n, d = futs[fut]
            resolved[(c, n)] = fut.result()
    print("without image:", [k for k, v in resolved.items() if not v],
          flush=True)
    out = {}
    for cca3, dishes in TOP40.items():
        lst = []
        if cca3 in EMBEDDED:
            e = EMBEDDED[cca3]
            lst.append({"n": e["n"], "i": e["i"], "d": e["d"]})
        for name, desc in dishes:
            if any(x["n"].lower() == name.lower() for x in lst):
                continue
            fn = resolved.get((cca3, name), "")
            if fn:
                lst.append({"n": name, "i": fn, "d": desc})
        out[cca3] = lst[:4]

    # Every other country: embedded dish + checkpoint dishes (<=2).
    need_desc = []
    for c in countries:
        cca3 = c["cca3"]
        if cca3 in TOP40:
            continue
        lst = []
        if cca3 in EMBEDDED:
            e = EMBEDDED[cca3]
            lst.append({"n": e["n"], "i": e["i"], "d": e["d"]})
        p = os.path.join(SP_DIR, cca3 + ".json")
        if os.path.exists(p):
            rows = json.load(open(p))
            for row in rows:
                if len(lst) >= 2:
                    break
                if any(x["n"].lower() == row["n"].lower()
                       for x in lst):
                    continue
                lst.append({"n": row["n"], "i": row["i"], "d": ""})
                need_desc.append((cca3, row["n"], row.get("desc", "")))
        if lst:
            out[cca3] = lst
    print(f"fetching descriptions for {len(need_desc)} dishes…",
          flush=True)
    descs = {}
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(dish_desc, n, fb): (c, n)
                for c, n, fb in need_desc}
        for fut in as_completed(futs):
            c, n = futs[fut]
            descs[(c, n)] = fut.result()
    for cca3, lst in out.items():
        for e in lst:
            if not e["d"] and (cca3, e["n"]) in descs:
                e["d"] = descs[(cca3, e["n"])]
    blob = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(blob)
    total = sum(len(v) for v in out.values())
    print(f"WROTE {OUT}: {len(blob.encode())} bytes, {len(out)} "
          f"countries, {total} dishes", flush=True)
    missing = [c["cca3"] for c in countries if c["cca3"] not in out]
    print("countries with NO dish:", missing, flush=True)
    print("countries with only 1 dish:",
          sum(1 for v in out.values() if len(v) == 1), flush=True)


if __name__ == "__main__":
    main()
