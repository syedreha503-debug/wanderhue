#!/usr/bin/env python3
"""Fix low-quality SPARQL dish entries found on review.

- Replace wrong/weak entries (a drink, a chocolate, a candy, a
  mislabelled foreign dish) with the country's iconic dish.
- Add a second dish where a country has only one.
- Rename MNE's generic "Creamy porridge" to its real name, Kačamak.
Images resolve via the same Wikipedia/Commons path; a fix whose
image cannot be resolved is skipped (original kept).
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_dishes_full import resolve_dish_image, DATA, OUT

# cca3 -> {old_name: (new_name, new_desc) or None to drop}
REPLACE = {
    "DNK": {"choklate ball": ("Smørrebrød", "Open rye-bread sandwiches piled with fish, meat or cheese.")},
    "IRL": {"chicken fillet roll": ("Irish Stew", "Lamb and potatoes slow-cooked into Ireland's classic stew."),
            "Spice burger": ("Colcannon", "Mashed potato mixed with kale and butter.")},
    "IRN": {"ayran": ("Ghormeh Sabzi", "Herb stew with kidney beans and lamb — Iran's beloved dish."),
            "laksa": ("Chelo Kebab", "Grilled kebab served over saffron rice.")},
    "BLR": {"sugared cranberries": ("Machanka", "Rich pork stew served with pancakes for dipping.")},
    "ALB": {"albanian stew": ("Byrek", "Flaky filo pie filled with cheese, spinach or meat.")},
    "BGD": {"Milli": ("Hilsa Fish Curry", "Bangladesh's prized hilsa fish in mustard curry.")},
    "NOR": {"Twist": ("Lutefisk", "Dried whitefish soaked in lye, a festive Norwegian classic.")},
    "NPL": {"mimosa sugar ball": ("Momos", "Steamed dumplings filled with meat or vegetables.")},
    "PAK": {"lassi": ("Biryani", "Fragrant spiced rice layered with meat — Pakistan's party dish.")},
    "MNE": {"Creamy porridge": None},  # rename only, keep image
}

# cca3 -> [(new_name, new_desc)] — second dish for 1-dish countries
ADD = {
    "CYP": [("Halloumi", "Grilled salty cheese, Cyprus' famous export.")],
    "ETH": [("Injera", "Spongy flatbread, the base of every Ethiopian meal.")],
    "JOR": [("Mansaf", "Lamb in yoghurt sauce over rice — Jordan's national dish.")],
    "KAZ": [("Beshbarmak", "Boiled meat over flat noodles — Kazakhstan's national dish.")],
    "LVA": [("Grey Peas with Bacon", "Grey peas with smoked bacon, Latvia's hearty classic.")],
    "PAN": [("Sancocho", "Hearty chicken soup with yam and corn.")],
    "SVN": [("Potica", "Rolled nut cake, Slovenia's festive classic.")],
    "TJK": [("Qurutob", "Bread soaked in yoghurt with vegetables — Tajikistan's national dish.")],
    "TZA": [("Ugali", "Firm maize porridge, the base of Tanzanian meals.")],
    "UZB": [("Plov", "Saffron rice with meat and carrots — Uzbek plov.")],
    "AGO": [("Funge", "Cassava porridge, Angola's everyday staple.")],
    "BTN": [("Phaksha Paa", "Pork cooked with chillies, a Bhutanese favourite.")],
    "BWA": [("Seswaa", "Slow-cooked shredded beef — Botswana's national dish.")],
    "DMA": [("Callaloo", "Leafy green soup, a Dominican home-cooked classic.")],
    "GLP": [("Colombo", "Curried meat with lime and spices, Guadeloupe's signature stew.")],
    "MLI": [("Tiguadege Na", "Peanut stew with meat, Mali's home-cooked classic.")],
    "WSM": [("Palusami", "Taro leaves baked in coconut cream, a Samoan classic.")],
    "BIH": [("Ćevapi", "Grilled minced-meat fingers with flatbread.")],
}

# Images known good already (reuse instead of re-resolving).
KNOWN_IMAGE = {
    ("BIH", "Ćevapi"): "Closeup%20grilled%20Serbian%20sausages%20%2849152328346%29.jpg",
}


def main():
    out = json.load(open(OUT))
    jobs = []
    for cca3, reps in REPLACE.items():
        for old, new in reps.items():
            if new:
                jobs.append((cca3, new[0]))
    for cca3, adds in ADD.items():
        for name, _ in adds:
            jobs.append((cca3, name))
    print(f"resolving {len(jobs)} fix images…", flush=True)
    resolved = {}
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(resolve_dish_image, n): (c, n)
                for c, n in jobs if (c, n) not in KNOWN_IMAGE}
        for fut in as_completed(futs):
            c, n = futs[fut]
            resolved[(c, n)] = fut.result()
    resolved.update(KNOWN_IMAGE)
    failed = [(c, n) for (c, n), v in resolved.items() if not v]
    print("fixes without image (skipped):", failed, flush=True)

    for cca3, reps in REPLACE.items():
        lst = out.get(cca3, [])
        for i, e in enumerate(lst):
            if e["n"] in reps:
                new = reps[e["n"]]
                if new is None:  # rename only
                    if cca3 == "MNE":
                        lst[i] = {"n": "Kačamak", "i": e["i"],
                                  "d": "Creamy cornmeal porridge, Montenegro's mountain staple."}
                    continue
                fn = resolved.get((cca3, new[0]), "")
                if fn:
                    lst[i] = {"n": new[0], "i": fn, "d": new[1]}
        out[cca3] = lst
    for cca3, adds in ADD.items():
        lst = out.get(cca3, [])
        for name, desc in adds:
            if len(lst) >= 2:
                break
            if any(x["n"].lower() == name.lower() for x in lst):
                continue
            fn = resolved.get((cca3, name), "")
            if fn:
                lst.append({"n": name, "i": fn, "d": desc})
        if lst:
            out[cca3] = lst
    blob = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(blob)
    total = sum(len(v) for v in out.values())
    print(f"WROTE {OUT}: {len(blob.encode())} bytes, {len(out)} "
          f"countries, {total} dishes", flush=True)
    print("countries with NO dish:",
          [c["cca3"] for c in json.load(open(os.path.join(DATA, "countries.json")))
           if c["cca3"] not in out], flush=True)


if __name__ == "__main__":
    main()
