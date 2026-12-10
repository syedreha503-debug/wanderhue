#!/usr/bin/env python3
"""Build src/data/did-you-know.json — one true, interesting fact per
country (all 250).

Source: first sentence of the country's English Wikipedia summary
(REST API, parallel). For the top 20 countries a punchier hand-curated
fact is used instead — only facts the author is confident are true;
everything else uses the Wikipedia first sentence verbatim.
Title fallbacks: common name -> alias map -> official name.

Format: {CCA3: "fact string"}.
"""
import json
import os
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

UA = {"User-Agent": "WanderHue/1.0 (student project)"}
DATA = "/home/hatch/workspace/wanderhue/src/data"
OUT = os.path.join(DATA, "did-you-know.json")

HAND = {
    "IND": "The Taj Mahal changes colour with the light of day.",
    "FRA": "France is the most visited country in the world.",
    "JPN": "Japan is made up of more than 6,800 islands.",
    "ITA": "Italy has more UNESCO World Heritage Sites than any other country.",
    "EGY": "The Great Pyramid of Giza was the tallest human-made structure for over 3,800 years.",
    "CHN": "The Great Wall of China is the longest wall in the world.",
    "USA": "Yellowstone, in the United States, was the world's first national park.",
    "GBR": "Big Ben is the name of the bell inside London's Elizabeth Tower, not the tower itself.",
    "AUS": "Australia is the only continent that is also a single country.",
    "BRA": "Brazil is home to around 60% of the Amazon rainforest.",
    "CAN": "Canada has the longest coastline of any country in the world.",
    "RUS": "Russia is the largest country in the world, spanning 11 time zones.",
    "MEX": "Mexico City is built on top of the ancient Aztec city of Tenochtitlan.",
    "ESP": "Spain produces more olive oil than any other country.",
    "DEU": "Germany is home to more than 20,000 castles.",
    "THA": "Thailand is home to the world's largest solid gold Buddha, weighing 5.5 tonnes.",
    "GRC": "Greece is the birthplace of the Olympic Games.",
    "TUR": "Istanbul is the only city in the world that sits on two continents.",
    "ISL": "Almost all of Iceland's electricity comes from renewable sources.",
    "NZL": "New Zealand was the first country in the world to give women the right to vote.",
}

ALIASES = {
    "TUR": "Turkey",
    "FSM": "Federated States of Micronesia",
    "COG": "Republic of the Congo",
    "COD": "Democratic Republic of the Congo",
    "CPV": "Cabo Verde",
    "GMB": "The Gambia",
    "BHS": "The Bahamas",
    "SGS": "South Georgia and the South Sandwich Islands",
    "MAF": "Collectivity of Saint Martin",
}

ABBR = {"St", "Mr", "Mrs", "Ms", "Dr", "Mt", "Ave", "Blvd", "No",
        "Vol", "Capt", "Lt", "Gen", "Sen", "Prof"}
DANGLING = set(("a an the in of on at by near from with and or to for as "
                "is was are were its it that which who").split())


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


def first_sentence(text, cap=160):
    clean = " ".join((text or "").split())
    parts = clean.split(". ")
    sent = parts[0]
    i = 1
    while i < len(parts) and sent.rsplit(" ", 1)[-1].rstrip(".") in ABBR:
        sent = sent + ". " + parts[i]
        i += 1
    if not sent.endswith("."):
        sent += "."
    if len(sent) <= cap:
        return clean_end(sent)
    best = -1
    for sep in [", ", "; ", " — ", " and ", " which ", " that ",
                " where ", " when ", " – "]:
        idx = sent.rfind(sep, 0, cap)
        if idx > 20:
            prefix = sent[:idx].strip()
            last = prefix.rsplit(" ", 1)[-1].lower().strip(".,")
            if last not in DANGLING and not re.match(
                    r"^\d+(st|nd|rd|th)$", last) and idx > best:
                best = idx
    if best > 0:
        return clean_end(sent[:best])
    return clean_end(" ".join(sent[:cap].split(" ")[:-1]))


def summary(title):
    slug = urllib.parse.quote(title.replace(" ", "_"), safe="_")
    url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + slug
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=15) as r:
        d = json.load(r)
    if d.get("type") == "disambiguation":
        return ""
    return (d.get("extract") or "").strip()


def fetch_fact(country):
    cca3, name, official = country
    if cca3 in HAND:
        return cca3, HAND[cca3], "hand"
    titles = [name]
    if cca3 in ALIASES:
        titles.append(ALIASES[cca3])
    if official and official != name:
        titles.append(official)
    for title in titles:
        try:
            extract = summary(title)
        except Exception:
            continue
        if extract:
            return cca3, first_sentence(extract), title
    return cca3, "", "FAILED"


def main():
    countries = json.load(open(os.path.join(DATA, "countries.json")))
    raw = {c["cca3"]: c for c in
           json.load(open("/home/hatch/workspace/wanderhue/scripts/_cache/countries_raw.json"))}
    todo = [(c["cca3"], c["name"],
             raw[c["cca3"]]["name"]["official"]) for c in countries]
    out, failed, sources = {}, [], {}
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(fetch_fact, t): t[0] for t in todo}
        done = 0
        for fut in as_completed(futs):
            cca3, fact, src = fut.result()
            done += 1
            if fact:
                out[cca3] = fact
                sources[cca3] = src
            else:
                failed.append(cca3)
            if done % 50 == 0:
                print(f"  {done}/{len(todo)}", flush=True)
    blob = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(blob)
    print(f"WROTE {OUT}: {len(blob.encode())} bytes, {len(out)} facts",
          flush=True)
    print("hand-curated:", sum(1 for s in sources.values() if s == "hand"),
          "| from Wikipedia:", sum(1 for s in sources.values()
                                   if s != "hand"))
    print("FAILED (no fact):", failed or "none", flush=True)


if __name__ == "__main__":
    main()
