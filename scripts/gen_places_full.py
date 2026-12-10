#!/usr/bin/env python3
"""Build src/data/places-full.json — 4-5 tourist places for EVERY country.

Two-stage approach (WDQS is very slow right now — the full query with
the P18 join 500s for several countries):
  Stage 1 (SPARQL, per country, 6 workers): the PROVEN query shape
    from generate_places.py — direct instance-of matches only, no
    GROUP BY, ORDER BY sitelink count DESC, LIMIT 24, dedupe by name
    — but WITHOUT the P18 join and OPTIONAL article (those are what
    blow the 60 s server timeout). Returns top 24 candidate places
    with their Wikidata QID, label, description, sitelinks.
  Stage 2 (Wikidata API + Wikipedia REST, parallel): for each
    country's candidates in order, fetch P18 images via wbgetentities
    (batched, 50 QIDs/call) and one-line facts via the Wikipedia REST
    summary (first sentence, <=80 chars, complete sentences only).
    Keep the first 5 candidates that have an image.
  The 38 countries already in src/data/places.json are reused as-is.

Checkpoints: stage-1 raw results are saved per country under
/tmp/places_stage1/<CCA3>.json as they complete, so a re-run resumes.
Run: python3 gen_places_full.py [--stage1-only] [--stage2-only]
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

UA = {"User-Agent": "WanderHue/1.0 (student project)"}
DATA = "/home/hatch/workspace/wanderhue/src/data"
STAGE1_DIR = "/home/hatch/workspace/wanderhue/scripts/_cache/places_stage1"
OUT = os.path.join(DATA, "places-full.json")
WORKERS = 6
PER_COUNTRY = 5

TYPES = """wd:Q570116 wd:Q33506 wd:Q207694 wd:Q3329412 wd:Q23413 wd:Q92026 wd:Q751876
    wd:Q16560 wd:Q16970 wd:Q32815 wd:Q44539 wd:Q5393308 wd:Q845945 wd:Q4989906
    wd:Q22698 wd:Q22746 wd:Q162875 wd:Q381885 wd:Q12518 wd:Q1440300 wd:Q1440476
    wd:Q2319498 wd:Q12280 wd:Q167346 wd:Q15835 wd:Q839954 wd:Q178507 wd:Q8502"""

ABBR = {"St", "Mr", "Mrs", "Ms", "Dr", "Mt", "Ave", "Blvd", "No",
        "Vol", "Capt", "Lt", "Gen", "Sen", "Prof"}
DANGLING = set(("a an the in of on at by near from with and or to for as "
                "is was are were its it that which who").split())


def sparql_stage1(qid):
    q = f"""SELECT ?place ?placeLabel ?desc ?links WHERE {{
  ?place wdt:P17 wd:{qid} .
  ?place wdt:P31 ?type .
  VALUES ?type {{ {TYPES} }}
  ?place wikibase:sitelinks ?links .
  FILTER(?links > 10)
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


def fetch_stage1(cca3, qid):
    path = os.path.join(STAGE1_DIR, cca3 + ".json")
    if os.path.exists(path):
        return cca3, json.load(open(path)), True
    for attempt in range(3):
        try:
            d = sparql_stage1(qid)
            cands, seen = [], set()
            for b in d["results"]["bindings"]:
                name = b["placeLabel"]["value"]
                if re.match(r"^Q\d+$", name) or name in seen:
                    continue
                seen.add(name)
                cands.append({
                    "qid": b["place"]["value"].rsplit("/", 1)[-1],
                    "n": name,
                    "d": (b.get("desc") or {}).get("value", ""),
                    "links": int(b["links"]["value"]),
                })
            json.dump(cands, open(path, "w"), ensure_ascii=False)
            return cca3, cands, False
        except Exception as e:
            print(f"  {cca3}: attempt {attempt+1} failed ({e})",
                  flush=True)
            time.sleep(10 * (attempt + 1))
    print(f"  {cca3}: FAILED after 3 attempts", flush=True)
    return cca3, [], False


def stage1(todo):
    os.makedirs(STAGE1_DIR, exist_ok=True)
    results = {}
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(fetch_stage1, c, q): c for c, q in todo}
        done = 0
        for fut in as_completed(futs):
            cca3, cands, cached = fut.result()
            results[cca3] = cands
            done += 1
            print(f"[{done}/{len(todo)}] {cca3}: {len(cands)} candidates"
                  + (" (cached)" if cached else ""), flush=True)
    return results


def get_images(qids):
    """qid -> Commons filename (URL-encoded, as places.json stores it)."""
    out = {}
    for i in range(0, len(qids), 50):
        chunk = qids[i:i + 50]
        url = ("https://www.wikidata.org/w/api.php?action=wbgetentities"
               "&ids=" + "|".join(chunk) +
               "&props=claims&format=json&formatversion=2")
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers=UA)
                with urllib.request.urlopen(req, timeout=30) as r:
                    d = json.load(r)
                break
            except Exception:
                time.sleep(5 * (attempt + 1))
                d = {"entities": {}}
        for qid, ent in d.get("entities", {}).items():
            p18 = (ent.get("claims") or {}).get("P18") or []
            for claim in p18:
                try:
                    fn = claim["mainsnak"]["datavalue"]["value"]
                except KeyError:
                    continue
                if fn:
                    out[qid] = urllib.parse.quote(fn, safe="")
                    break
    return out


def clean_end(text):
    t = (text or "").strip()
    t = re.sub(r",\s*\.\s*$", ".", t)
    t = re.sub(r"\.\.+$", ".", t)
    t = t.replace("…", "").strip()
    t = re.sub(r"[,;:]+$", "", t)
    words = t.split(" ")
    while words:
        last = words[-1].lower().replace(".", "").replace(",", "")
        if last in DANGLING or re.match(r"^\d+(st|nd|rd|th)$", last):
            words.pop()
        else:
            break
    t = re.sub(r"[,;:]+$", "", " ".join(words))
    if not t:
        return ""
    return t if t.endswith(".") else t + "."


def first_sentence(text):
    clean = " ".join((text or "").split())
    parts = clean.split(". ")
    sent = parts[0]
    i = 1
    while i < len(parts) and sent.rsplit(" ", 1)[-1].rstrip(".") in ABBR:
        sent = sent + ". " + parts[i]
        i += 1
    if not sent.endswith("."):
        sent += "."
    if len(sent) <= 80:
        return clean_end(sent)
    best = -1
    for sep in [", ", "; ", " — ", " and ", " which ", " that ",
                " where ", " when ", " – "]:
        idx = sent.rfind(sep, 0, 80)
        if idx > 20:
            prefix = sent[:idx].strip()
            last = prefix.rsplit(" ", 1)[-1].lower().strip(".,")
            if last not in DANGLING and not re.match(
                    r"^\d+(st|nd|rd|th)$", last) and idx > best:
                best = idx
    if best > 0:
        return clean_end(sent[:best])
    return clean_end(" ".join(sent[:80].split(" ")[:-1]))


def fetch_fact(name):
    slug = urllib.parse.quote(name.replace(" ", "_"), safe="_")
    url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + slug
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=15) as r:
                d = json.load(r)
            if d.get("type") == "disambiguation":
                return ""
            extract = (d.get("extract") or "").strip()
            return first_sentence(extract) if extract else ""
        except Exception:
            time.sleep(3)
    return ""


def short(text, n):
    text = (text or "").strip()
    if len(text) <= n:
        return text
    cut = text[:n].rsplit(" ", 1)[0]
    return (cut or text[:n])


def stage2(results):
    # Collect every candidate QID needing an image, fetch in bulk.
    # Candidates hand-added by hand_places.py already carry "i"
    # (image) and "f" (fact) — those skip the lookups below.
    all_qids = []
    for cands in results.values():
        all_qids.extend(c["qid"] for c in cands if not c.get("i"))
    print(f"fetching images for {len(all_qids)} candidate places…",
          flush=True)
    images = get_images(sorted(set(all_qids))) if all_qids else {}
    print(f"got images for {len(images)}/{len(set(all_qids))}",
          flush=True)
    # Facts: fetch in parallel for the places that will actually ship
    # and don't already have one.
    out = {}
    with ThreadPoolExecutor(max_workers=12) as ex:
        for cca3, cands in sorted(results.items()):
            chosen = [c for c in cands
                      if c.get("i") or c["qid"] in images][:PER_COUNTRY]
            futs = {ex.submit(fetch_fact, c["n"]): c for c in chosen
                    if not c.get("f")}
            facts = {}
            for fut in as_completed(futs):
                facts[futs[fut]["n"]] = fut.result()
            entries = []
            for idx, c in enumerate(chosen):
                img = c.get("i") or images.get(c["qid"])
                if not img:
                    continue
                fact = c.get("f") or facts.get(c["n"], "")
                e = {"n": c["n"], "i": img, "f": fact}
                if not fact:
                    e["d"] = short(c["d"], 60)
                entries.append((idx, e))
            entries.sort()
            out[cca3] = [e for _, e in entries]
    return out


def main():
    countries = json.load(open(os.path.join(DATA, "countries.json")))
    qids = json.load(open("/home/hatch/workspace/wanderhue/scripts/_cache/qids.json"))
    qids["UNK"] = "Q1246"  # Kosovo — no P298 code in the dump
    existing = json.load(open(os.path.join(DATA, "places.json")))
    todo = [(c["cca3"], qids[c["cca3"]]) for c in countries
            if c["cca3"] not in existing and c["cca3"] in qids]
    print(f"{len(countries)} countries, {len(existing)} embedded, "
          f"{len(todo)} to fetch", flush=True)
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    if only != "--stage2-only":
        results = stage1(todo)
    else:
        results = {}
        for cca3, _ in todo:
            p = os.path.join(STAGE1_DIR, cca3 + ".json")
            if os.path.exists(p):
                results[cca3] = json.load(open(p))
    if only == "--stage1-only":
        print("stage 1 done; stopping before stage 2", flush=True)
        return
    new = stage2(results)
    merged = dict(existing)
    for cca3, places in new.items():
        if places:
            merged[cca3] = places
    blob = json.dumps(merged, ensure_ascii=False, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(blob)
    total = sum(len(v) for v in merged.values())
    print(f"WROTE {OUT}: {len(blob.encode())} bytes, {len(merged)} "
          f"countries, {total} places", flush=True)
    thin = {c: len(v) for c, v in merged.items() if len(v) < 4}
    missing = [c["cca3"] for c in countries if c["cca3"] not in merged]
    print("countries with <4 places:", thin or "none", flush=True)
    print("countries missing entirely:", missing or "none", flush=True)
    failed = [c for c, _ in todo if c not in results or not results[c]]
    print("stage-1 failures (0 candidates):", failed or "none", flush=True)


if __name__ == "__main__":
    main()
