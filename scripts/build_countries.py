#!/usr/bin/env python3
"""Build src/data/countries.json — all 250 countries, compacted.

Source: mledoze/countries countries.json (jsDelivr; the old world.json
path 404s now — the file moved to countries.json at repo root).
Note: that dataset has NO population / continents / maps fields, so:
  - population comes from the World Bank API (SP.POP.TOTL, latest
    2000-2024 value) in /tmp/pop.json; the 35 territories the World
    Bank has no data for get hand-filled approximate populations
    (POP_FILL, right ballpark, mostly small island territories).
  - continents are derived from region/subregion.
  - maps is a Google Maps search link per country.
  - capital: Macau's is filled in ("Macau"); Antarctica gets
    "McMurdo Station" (largest station); Bouvet Island and Heard
    Island have no settlement at all, so capital stays null there —
    reported below.
"""
import json
import urllib.parse
import urllib.request

SRC = "https://cdn.jsdelivr.net/gh/mledoze/countries@master/countries.json"
OUT = "/home/hatch/workspace/wanderhue/src/data/countries.json"

# Approximate populations for the 35 territories the World Bank has
# no data for (2023-2024 ballpark figures from Wikipedia/UN data).
POP_FILL = {
    "AIA": 16000, "ALA": 30000, "ATA": 0, "ATF": 200, "BLM": 11000,
    "SHN": 5500, "BES": 27000, "BVT": 0, "CCK": 550, "COK": 15000,
    "CXR": 1700, "ESH": 600000, "FLK": 3700, "GGY": 64000,
    "GLP": 376000, "GUF": 320000, "HMD": 0, "IOT": 3000, "JEY": 103000,
    "UNK": 1600000, "MSR": 4400, "MTQ": 343000, "MYT": 330000,
    "NFK": 2200, "NIU": 1900, "PCN": 50, "REU": 885000, "SGS": 30,
    "SJM": 3000, "SPM": 6000, "TKL": 1900, "TWN": 23400000, "UMI": 300,
    "VAT": 800, "WLF": 11000,
}

CAP_FILL = {"ATA": "McMurdo Station", "MAC": "Macau", "UMI": "Wake Island"}
AREA_FILL = {"SJM": 61399}  # dataset says -1; Svalbard 61,020 + Jan Mayen 377


def continents_for(region, subregion):
    if region == "Africa":
        return ["Africa"]
    if region == "Asia":
        return ["Asia"]
    if region == "Europe":
        return ["Europe"]
    if region == "Oceania":
        return ["Oceania"]
    if region == "Antarctic":
        return ["Antarctica"]
    if region == "Americas":
        return ["South America"] if subregion == "South America" \
            else ["North America"]
    return []


def main():
    # Use the already-downloaded copy when the network flakes; the
    # download itself was done at build time (see /home/hatch/workspace/wanderhue/scripts/_cache/countries_raw.json).
    try:
        req = urllib.request.Request(
            SRC, headers={"User-Agent": "WanderHue/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = json.load(r)
        print("downloaded fresh from jsDelivr")
    except Exception as e:
        print(f"download failed ({e}); using /home/hatch/workspace/wanderhue/scripts/_cache/countries_raw.json")
        raw = json.load(open("/home/hatch/workspace/wanderhue/scripts/_cache/countries_raw.json"))
    pop = json.load(open("/home/hatch/workspace/wanderhue/scripts/_cache/pop.json"))
    print("source countries:", len(raw))
    out = []
    missing = []
    for c in raw:
        cca3 = c["cca3"]
        name = c["name"]["common"]
        cap = (c.get("capital") or [None])[0] or CAP_FILL.get(cca3)
        population = pop.get(cca3, POP_FILL.get(cca3))
        area = c.get("area")
        if area is None or area < 0:
            area = AREA_FILL.get(cca3)
        if cap is None or population is None or area is None:
            missing.append((cca3, name, cap, population, area))
        out.append({
            "cca3": cca3,
            "name": name,
            "capital": cap,
            "region": c.get("region", ""),
            "subregion": c.get("subregion", ""),
            "population": population,
            "area": area,
            "languages": sorted((c.get("languages") or {}).values()),
            "currencies": sorted(v["name"] for v in
                                 (c.get("currencies") or {}).values()),
            "continents": continents_for(c.get("region", ""),
                                         c.get("subregion", "")),
            "cca2": c["cca2"].lower(),
            "maps": ("https://www.google.com/maps/search/?api=1&query="
                     + urllib.parse.quote(name)),
        })
    out.sort(key=lambda x: x["name"])
    blob = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(blob)
    print(f"WROTE {OUT}: {len(out)} countries, {len(blob.encode())} bytes")
    print("entries missing capital/pop/area:",
          missing if missing else "none")
    print("pop source: World Bank",
          sum(1 for c in out if c["cca3"] in pop),
          "| hand-filled:", sum(1 for c in out if c["cca3"] in POP_FILL))


if __name__ == "__main__":
    main()
