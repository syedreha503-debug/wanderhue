#!/usr/bin/env python3
"""Generate WanderHue's embedded places data (src/data/places.json).

Runs the finished Wikidata SPARQL query once per country (from this VM),
and saves the top places per country: name + thumbnail URL + one short
interesting fact. The fact is the first sentence of the place's English
Wikipedia summary (via the REST API), trimmed to about 80 characters;
where no summary exists the fact is empty and the generic Wikidata
description is kept instead as a fallback. The app uses this data
instantly for the ~25 most popular countries, and the live SPARQL query
for everywhere else.

Budget: keep the file at most ~25 KB, so the Vercel deploy (which inlines
source files through one ~128 KB CLI argument) still fits. Image URLs
are stored as just the Wikimedia Commons filename (after
"Special:FilePath/") — src/places.js rebuilds the full thumbnail URL
at runtime — which saves ~60 bytes per place. If facts push the file
over budget, facts are shortened first, then the last place of each
country is dropped.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

TYPES = """wd:Q570116 wd:Q33506 wd:Q207694 wd:Q3329412 wd:Q23413 wd:Q92026 wd:Q751876
    wd:Q16560 wd:Q16970 wd:Q32815 wd:Q44539 wd:Q5393308 wd:Q845945 wd:Q4989906
    wd:Q22698 wd:Q22746 wd:Q162875 wd:Q381885 wd:Q12518 wd:Q1440300 wd:Q1440476
    wd:Q2319498 wd:Q12280 wd:Q167346 wd:Q15835 wd:Q839954 wd:Q178507 wd:Q8502"""

# (cca3, Wikidata QID) — the ~25 most popular tourist countries, plus
# Afghanistan and the first ~20 alphabetical countries (users tend to
# open the top of the A-list first).
COUNTRIES = [
    ("FRA", "Q142"), ("USA", "Q30"), ("ITA", "Q38"), ("ESP", "Q29"),
    ("JPN", "Q17"), ("IND", "Q668"), ("GBR", "Q145"), ("DEU", "Q183"),
    ("THA", "Q869"), ("CHN", "Q148"), ("MEX", "Q96"), ("TUR", "Q43"),
    ("GRC", "Q41"), ("EGY", "Q79"), ("BRA", "Q155"), ("AUS", "Q408"),
    ("CAN", "Q16"), ("NLD", "Q55"), ("CHE", "Q39"), ("AUT", "Q40"),
    ("PRT", "Q45"), ("ARE", "Q878"), ("IDN", "Q252"), ("KOR", "Q884"),
    ("VNM", "Q881"),
    ("AFG", "Q889"), ("ALB", "Q222"), ("DZA", "Q262"), ("AND", "Q228"),
    ("AGO", "Q916"), ("AIA", "Q25228"), ("ATA", "Q51"), ("ATG", "Q781"),
    ("ARG", "Q414"), ("ARM", "Q399"), ("ABW", "Q21203"), ("AZE", "Q227"),
    ("BHS", "Q778"), ("BHR", "Q398"), ("BGD", "Q902"), ("BRB", "Q244"),
    ("BLR", "Q184"), ("BEL", "Q31"), ("BLZ", "Q242"), ("BEN", "Q962"),
]

MAX_BYTES = 25600
PER_COUNTRY = 5


def sparql(country_qid, limit):
    # DISTINCT rows ordered by sitelink count (no GROUP BY/SAMPLE — the
    # grouped query times out on Wikidata for some countries). A place
    # with several images takes several rows, so ask for 3x the limit
    # and dedupe by name in fetch_country. ?article is the place's
    # English Wikipedia article, used to fetch its interesting fact.
    q = f"""SELECT DISTINCT ?place ?placeLabel ?image ?article ?desc ?links WHERE {{
  ?place wdt:P17 wd:{country_qid} .
  ?place wdt:P31 ?type .
  VALUES ?type {{ {TYPES} }}
  ?place wdt:P18 ?image .
  ?place wikibase:sitelinks ?links .
  FILTER(?links > 10)
  FILTER(?place != wd:{country_qid})
  OPTIONAL {{ ?place schema:description ?desc . FILTER(LANG(?desc) = "en") }}
  OPTIONAL {{ ?article schema:about ?place ;
    schema:isPartOf <https://en.wikipedia.org/> . }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
}}
ORDER BY DESC(?links)
LIMIT {limit}"""
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode(
        {"query": q, "format": "json"})
    req = urllib.request.Request(
        url, headers={"User-Agent": "WanderHue/1.0 (student project)"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)


def filepart(url):
    # P18 comes back as an http:// Special:FilePath link; store just the
    # filename — src/places.js rebuilds the full thumbnail URL at
    # runtime. If the URL is some other shape, keep the whole thing and
    # places.js will use it as-is.
    m = re.search(r"Special:FilePath/(.+)$", url)
    return m.group(1) if m else url


def short(text, n):
    text = (text or "").strip()
    if len(text) <= n:
        return text
    cut = text[:n].rsplit(" ", 1)[0]
    return (cut or text[:n]) + "…"


def dump(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


ABBR = {"St", "Mr", "Mrs", "Ms", "Dr", "Mt", "Ave", "Blvd", "No",
        "Vol", "Capt", "Lt", "Gen", "Sen", "Prof"}


def first_sentence(text):
    # First sentence of a Wikipedia extract, without cutting on an
    # abbreviation like "St." or "Mt.".
    text = " ".join((text or "").split())
    parts = text.split(". ")
    sent = parts[0]
    i = 1
    while i < len(parts) and sent.rsplit(" ", 1)[-1].rstrip(".") in ABBR:
        sent = sent + ". " + parts[i]
        i += 1
    if not sent.endswith("."):
        sent += "."
    return sent


def fetch_fact(article_title, name):
    # One short interesting fact: the first sentence of the place's
    # English Wikipedia summary. Try the exact article from Wikidata
    # first, then a lookup by place name. "" when nothing is found —
    # the caller keeps the generic description instead.
    for title in (article_title, name):
        if not title:
            continue
        slug = urllib.parse.quote(title.replace(" ", "_"), safe="_")
        url = ("https://en.wikipedia.org/api/rest_v1/page/summary/"
               + slug)
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "WanderHue/1.0 (student project)"})
            with urllib.request.urlopen(req, timeout=10) as r:
                d = json.load(r)
            if d.get("type") == "disambiguation":
                continue
            extract = (d.get("extract") or "").strip()
            if not extract:
                continue
            return short(first_sentence(extract), 80)
        except Exception:
            continue
    return ""


def fetch_country(cca3, qid):
    for attempt in range(3):
        try:
            d = sparql(qid, PER_COUNTRY * 3)
            places, seen = [], set()
            for b in d["results"]["bindings"]:
                name = b["placeLabel"]["value"]
                # No English label: the label service falls back to the
                # bare item id ("Q219279") — never save that as a name.
                if re.match(r"^Q\d+$", name):
                    continue
                if name in seen:
                    continue
                seen.add(name)
                art = b.get("article", {}).get("value", "")
                article = (urllib.parse.unquote(art.rsplit("/", 1)[-1])
                           if art else "")
                fact = fetch_fact(article, name)
                entry = {
                    "n": name,
                    "i": filepart(b["image"]["value"]),
                    "f": fact,
                }
                if not fact:
                    # No Wikipedia summary: keep the generic Wikidata
                    # description so the card still has a line of text.
                    entry["d"] = short(
                        b.get("desc", {}).get("value", ""), 60)
                places.append(entry)
                if len(places) >= PER_COUNTRY:
                    break
            return places
        except Exception as e:
            print(f"  {cca3}: attempt {attempt + 1} failed ({e}), retrying…",
                  flush=True)
            time.sleep(8)
    print(f"  {cca3}: FAILED after 3 attempts", flush=True)
    return []


def main():
    # Chunked runs for speed (Wikidata is slow): pass start, end and an
    # output path to cover only COUNTRIES[start:end] and write that
    # slice raw (no budget enforcement — the merge step enforces it).
    #   python3 generate_places.py 0 12 /tmp/places_part0.json
    # With no arguments the whole list is generated into places.json.
    start, end = 0, len(COUNTRIES)
    out_path = os.path.expanduser(
        "~/workspace/wanderhue/src/data/places.json")
    partial = False
    if len(sys.argv) >= 4:
        start, end = int(sys.argv[1]), int(sys.argv[2])
        out_path = sys.argv[3]
        partial = True
    todo = COUNTRIES[start:end]
    print(f"chunk [{start}:{end}] — {len(todo)} countries -> {out_path}",
          flush=True)

    out = {}
    skipped = []
    for cca3, qid in todo:
        print(f"{cca3} ({qid})…", flush=True)
        places = fetch_country(cca3, qid)
        # Only embed a country when the query found at least 3 places
        # with photos — anything less is not worth the bytes, and the
        # live query still covers it.
        if len(places) >= 3:
            out[cca3] = places
            print(f"  -> {len(places)} places: " +
                  ", ".join(p["n"] for p in places), flush=True)
        else:
            skipped.append((cca3, len(places)))
            print(f"  -> SKIPPED: only {len(places)} places", flush=True)
        time.sleep(3)  # be gentle with the free endpoint

    blob = dump(out)
    if not partial:
        # Enforce the size budget: first shorten facts (and fallback
        # descriptions), then drop the last place of each country, until
        # the file fits. Keep at least 3 places per country.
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

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(blob)
    size = len(blob.encode("utf-8"))
    total = sum(len(v) for v in out.values())
    with_facts = sum(1 for data in out.values() for p in data if p.get("f"))
    print(f"WROTE {out_path}: {size} bytes, {len(out)} countries, "
          f"{total} places ({with_facts} with facts)", flush=True)
    print("countries:", ", ".join(sorted(out)), flush=True)
    if skipped:
        print("skipped (<3 places): " +
              ", ".join(f"{c} ({n})" for c, n in skipped), flush=True)


if __name__ == "__main__":
    main()
