#!/usr/bin/env python3
"""Gap-fill for places stage 1: countries with <3 candidates (or whose
query failed 3x with 500s) get a second chance.

- Missing checkpoint file (failed): re-run the ORIGINAL stage-1 query.
- 0-2 candidates: run a RELAXED query — sitelinks > 3 instead of
  > 10, plus extra place types a small territory's sights tend to be
  (national park, beach, lighthouse, island, bay, lake, waterfall) —
  and merge with the existing candidates (dedupe by QID).
Checkpoints are overwritten in place; gen_places_full.py --stage2-only
(or a full run) then builds places-full.json from them.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_places_full import (TYPES, DATA, STAGE1_DIR, sparql_stage1,
                             fetch_stage1)

UA = {"User-Agent": "WanderHue/1.0 (student project)"}

EXTRA_TYPES = ("wd:Q46169 wd:Q40080 wd:Q39715 wd:Q23442 wd:Q39594 "
               "wd:Q23397 wd:Q34038")  # national park, beach, lighthouse,
# island, bay, lake, waterfall


def sparql_relaxed(qid):
    types = TYPES + "\n    " + EXTRA_TYPES
    q = f"""SELECT ?place ?placeLabel ?desc ?links WHERE {{
  ?place wdt:P17 wd:{qid} .
  ?place wdt:P31 ?type .
  VALUES ?type {{ {types} }}
  ?place wikibase:sitelinks ?links .
  FILTER(?links > 3)
  FILTER(?place != wd:{qid})
  OPTIONAL {{ ?place schema:description ?desc . FILTER(LANG(?desc) = "en") }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
}}
ORDER BY DESC(?links)
LIMIT 24"""
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode(
        {"query": q, "format": "json"})
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def gapfill(cca3, qid, existing):
    for attempt in range(3):
        try:
            d = sparql_relaxed(qid)
            seen = {c["qid"] for c in existing}
            merged = list(existing)
            for b in d["results"]["bindings"]:
                name = b["placeLabel"]["value"]
                q = b["place"]["value"].rsplit("/", 1)[-1]
                if re.match(r"^Q\d+$", name) or q in seen:
                    continue
                seen.add(q)
                merged.append({
                    "qid": q, "n": name,
                    "d": (b.get("desc") or {}).get("value", ""),
                    "links": int(b["links"]["value"]),
                })
            merged.sort(key=lambda c: -c["links"])
            return merged[:24]
        except Exception as e:
            print(f"  {cca3}: relaxed attempt {attempt+1} failed ({e})",
                  flush=True)
            time.sleep(10 * (attempt + 1))
    return existing


def main():
    countries = json.load(open(os.path.join(DATA, "countries.json")))
    qids = json.load(open("/home/hatch/workspace/wanderhue/scripts/_cache/qids.json"))
    qids["UNK"] = "Q1246"
    existing = json.load(open(os.path.join(DATA, "places.json")))
    todo_relaxed, todo_retry = [], []
    for c in countries:
        cca3 = c["cca3"]
        if cca3 in existing:
            continue
        p = os.path.join(STAGE1_DIR, cca3 + ".json")
        if not os.path.exists(p):
            todo_retry.append((cca3, qids[cca3]))
        else:
            n = len(json.load(open(p)))
            if n < 3:
                todo_relaxed.append((cca3, qids[cca3]))
    print(f"retry (failed): {len(todo_retry)} {[c for c, _ in todo_retry]}",
          flush=True)
    print(f"relaxed (<3 candidates): {len(todo_relaxed)} "
          f"{[c for c, _ in todo_relaxed]}", flush=True)
    # Retries first (original query, uses fetch_stage1's own retries).
    if todo_retry:
        with ThreadPoolExecutor(max_workers=3) as ex:
            futs = {ex.submit(fetch_stage1, c, q): c
                    for c, q in todo_retry}
            for fut in as_completed(futs):
                cca3, cands, _ = fut.result()
                print(f"  retry {cca3}: {len(cands)} candidates",
                      flush=True)
                if len(cands) < 3:
                    todo_relaxed.append((cca3, qids[cca3]))
    # Relaxed queries for the still-thin countries.
    def run_relaxed(args):
        cca3, qid = args
        p = os.path.join(STAGE1_DIR, cca3 + ".json")
        cur = json.load(open(p)) if os.path.exists(p) else []
        merged = gapfill(cca3, qid, cur)
        json.dump(merged, open(p, "w"), ensure_ascii=False)
        return cca3, len(cur), len(merged)
    if todo_relaxed:
        with ThreadPoolExecutor(max_workers=3) as ex:
            futs = {ex.submit(run_relaxed, a): a[0]
                    for a in todo_relaxed}
            for fut in as_completed(futs):
                cca3, before, after = fut.result()
                print(f"  relaxed {cca3}: {before} -> {after} candidates",
                      flush=True)
    # Final tally.
    thin, missing = [], []
    for c in countries:
        cca3 = c["cca3"]
        if cca3 in existing:
            continue
        p = os.path.join(STAGE1_DIR, cca3 + ".json")
        if not os.path.exists(p):
            missing.append(cca3)
        elif len(json.load(open(p))) < 3:
            thin.append((cca3, len(json.load(open(p)))))
    print("still <3 candidates:", thin or "none", flush=True)
    print("still missing:", missing or "none", flush=True)


if __name__ == "__main__":
    main()
