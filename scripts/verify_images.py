#!/usr/bin/env python3
"""HEAD-check EVERY Commons image shipped in the WanderHue data files.

Builds https://commons.wikimedia.org/wiki/Special:FilePath/<file>?width=400
for each image in places-full.json, dishes-full.json, places.json and
dishes.json, checks HTTP 200 in parallel (8 workers, retry on 429 with
backoff — Wikimedia throttles this VM when hit hard).

Writes /tmp/image_check.json: {filename: {"ok": bool, "status": int,
"where": [(file, cca3, name), ...]}}. Failures are fixed by hand (or by
the replace step) afterwards — this script only reports.
"""
import json
import time
import urllib.parse
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

UA = {"User-Agent": "WanderHue/1.0 (student project)"}
DATA = "/home/hatch/workspace/wanderhue/src/data"
OUT = "/tmp/image_check.json"


def collect():
    files = {}  # filename -> list of (datafile, cca3, name)
    def add(fn, where):
        if not fn or fn.startswith("http"):
            return
        files.setdefault(fn, []).append(where)
    places = json.load(open(f"{DATA}/places-full.json"))
    for cca3, lst in places.items():
        for p in lst:
            add(p.get("i"), ("places-full.json", cca3, p.get("n")))
    dishes = json.load(open(f"{DATA}/dishes-full.json"))
    for cca3, lst in dishes.items():
        for d in lst:
            add(d.get("i"), ("dishes-full.json", cca3, d.get("n")))
    emb_p = json.load(open(f"{DATA}/places.json"))
    for cca3, lst in emb_p.items():
        for p in lst:
            add(p.get("i"), ("places.json", cca3, p.get("n")))
    emb_d = json.load(open(f"{DATA}/dishes.json"))
    for cca3, d in emb_d.items():
        add(d.get("i"), ("dishes.json", cca3, d.get("n")))
    return files


def check(fn):
    url = ("https://commons.wikimedia.org/wiki/Special:FilePath/"
           + fn + "?width=400")
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=UA, method="HEAD")
            with urllib.request.urlopen(req, timeout=20) as r:
                return fn, r.status, True
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(10 * (attempt + 1))
                continue
            return fn, e.code, False
        except Exception:
            time.sleep(5 * (attempt + 1))
    return fn, 0, False


def main():
    files = collect()
    print(f"checking {len(files)} unique images…", flush=True)
    results = {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(check, fn): fn for fn in files}
        done = 0
        for fut in as_completed(futs):
            fn, status, ok = fut.result()
            results[fn] = {"ok": ok, "status": status,
                           "where": files[fn]}
            done += 1
            if done % 200 == 0:
                print(f"  {done}/{len(files)}", flush=True)
    json.dump(results, open(OUT, "w"), ensure_ascii=False)
    bad = {fn: v for fn, v in results.items() if not v["ok"]}
    print(f"checked {len(results)} images: {len(results)-len(bad)} OK, "
          f"{len(bad)} FAILED", flush=True)
    for fn, v in sorted(bad.items()):
        print(f"  FAIL {v['status']} {fn} :: {v['where'][:2]}", flush=True)


if __name__ == "__main__":
    main()
