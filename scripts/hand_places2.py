#!/usr/bin/env python3
"""Second top-up round for places: bring every 0-2-place country to
>=3, and the larger 3-place countries to 4. Also removes Koutammakou
from BEN (it is in Togo, not Benin — Wikidata lists it under both).
Appends to the stage-1 checkpoint files; re-run gen_places_full.py
--stage2-only afterwards.
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_places_full import DATA, STAGE1_DIR
from hand_places import resolve_place

# cca3 -> [place names to add]
ADD = {
    # 0-2 place countries -> >=3
    "IOT": ["Diego Garcia", "Peros Banhos", "Salomon Islands"],
    "NIU": ["Alofi", "Togo Chasm", "Avaiki Cave"],
    "BDI": ["Kibira National Park", "Lake Tanganyika"],
    "BEN": ["Ganvie", "Pendjari National Park"],
    "COM": ["Mount Karthala", "Moroni"],
    "FJI": ["Taveuni", "Sigatoka Sand Dunes"],
    "GUY": ["Kaieteur Falls", "Georgetown, Guyana"],
    "SGS": ["Grytviken"],
    "SLB": ["Honiara", "Marovo Island"],
    "SSD": ["Juba", "Boma National Park"],
    "SUR": ["Paramaribo", "Brownsberg Nature Park"],
    "SWZ": ["Sibebe Rock", "Mlawula Nature Reserve"],
    "TGO": ["Lomé", "Togoville"],
    # 3-place countries -> 4
    "AGO": ["Kalandula Falls"],
    "AIA": ["Sandy Ground"],
    "ATF": ["Crozet Islands"],
    "BWA": ["Okavango Delta"],
    "CPV": ["Sal Island"],
    "GIN": ["Fouta Djallon"],
    "HKG": ["Victoria Peak"],
    "HTI": ["Citadelle Laferrière"],
    "LBR": ["Monrovia"],
    "LSO": ["Maletsunyane Falls"],
    "NER": ["Ténéré"],
    "TON": ["Ha'amonga 'a Maui"],
    "URY": ["Montevideo"],
    "TCD": ["Zakouma National Park"],
    "BMU": ["Horseshoe Bay, Bermuda"],
    "PCN": ["Henderson Island"],
    "PLW": ["Rock Islands"],
    "PRI": ["El Yunque National Forest"],
    "SHN": ["Jamestown, Saint Helena"],
    "SJM": ["Svalbard Global Seed Vault"],
}

# cca3 -> [names to remove from the checkpoint]
REMOVE = {
    "BEN": ["Koutammakou"],
}


def main():
    for cca3, names in REMOVE.items():
        p = os.path.join(STAGE1_DIR, cca3 + ".json")
        cur = json.load(open(p))
        cur = [c for c in cur if c["n"] not in names]
        json.dump(cur, open(p, "w"), ensure_ascii=False)
        print(f"  {cca3}: removed {names}", flush=True)
    jobs = [(c, n) for c, names in ADD.items() for n in names]
    print(f"resolving {len(jobs)} top-up places…", flush=True)
    resolved = {}
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(resolve_place, n): (c, n) for c, n in jobs}
        for fut in as_completed(futs):
            c, n = futs[fut]
            resolved[(c, n)] = fut.result()
    noimg = [(c, n) for (c, n), (fn, _) in resolved.items() if not fn]
    print("without image (skipped):", noimg, flush=True)
    for cca3, names in ADD.items():
        p = os.path.join(STAGE1_DIR, cca3 + ".json")
        cur = json.load(open(p)) if os.path.exists(p) else []
        have = {c["n"].lower() for c in cur}
        for name in names:
            if name.lower() in have:
                continue
            fn, fact = resolved.get((cca3, name), ("", ""))
            if not fn:
                continue
            cur.append({"qid": "", "n": name, "d": "", "links": 1,
                        "i": fn, "f": fact})
            have.add(name.lower())
        json.dump(cur, open(p, "w"), ensure_ascii=False)
        print(f"  {cca3}: {len(cur)} candidates now", flush=True)


if __name__ == "__main__":
    main()
