#!/usr/bin/env python3
"""Hand-curate places for the 35 countries the Wikidata queries cannot
cover (mostly overseas territories: their sights carry P17 = the
sovereign state, not the territory, and the P131* path times out on
WDQS). Place names come from knowledge; images resolve via the
Wikipedia article thumbnail (Commons search as fallback) and facts
from the article summary's first sentence — the same path as the dish
resolver. Entries are appended to the stage-1 checkpoint files, so
gen_places_full.py (stage 2) picks them up with their images/facts
already set.

Existing candidates per country (from the relaxed query) are kept
first; hand-added places fill up to 4-5 total.
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_places_full import (DATA, STAGE1_DIR, fetch_fact, first_sentence)
from gen_dishes_full import wiki_thumb_filename, commons_search_filename

# cca3 -> [place names] (only as many as needed to reach ~4 total)
HAND = {
    "ASM": ["Pago Pago", "National Park of American Samoa", "Ofu Beach", "Aunu'u Island"],
    "AIA": ["Shoal Bay", "Meads Bay"],
    "ATA": ["South Pole", "Mount Erebus", "McMurdo Station", "Antarctic Peninsula"],
    "BVT": ["Bouvet Island", "Olavtoppen", "Kapp Circoncision"],
    "VGB": ["The Baths", "Cane Garden Bay", "Jost Van Dyke"],
    "BES": ["Washington Slagbaai National Park", "Bonaire National Marine Park", "Klein Bonaire", "Kralendijk"],
    "CYM": ["Seven Mile Beach", "Stingray City"],
    "CXR": ["Christmas Island National Park", "The Grotto", "Flying Fish Cove", "Ethel Beach"],
    "CCK": ["Direction Island", "Home Island", "Pulu Keeling National Park"],
    "GUF": ["Cayenne", "Devil's Island", "Guiana Space Centre", "Kaw Marshes"],
    "PYF": ["Bora Bora", "Moorea", "Tahiti", "Huahine"],
    "ATF": ["Kerguelen Islands", "Port-aux-Français", "Amsterdam Island"],
    "GIB": ["Rock of Gibraltar", "St. Michael's Cave"],
    "GLP": ["La Soufrière", "Pointe des Châteaux", "Les Saintes", "Deshaies"],
    "GUM": ["Tumon Bay", "Two Lovers Point", "Latte of Freedom", "War in the Pacific National Historical Park"],
    "HMD": ["Heard Island", "Mawson Peak", "McDonald Islands"],
    "MAC": ["Ruins of St. Paul's", "Senado Square", "A-Ma Temple", "Macau Tower"],
    "MTQ": ["Mount Pelée", "Les Anses d'Arlet", "Diamond Rock", "Fort-de-France"],
    "MYT": ["Mount Choungui", "Mamoudzou", "Saziley Beach", "Petite-Terre"],
    "MSR": ["Soufrière Hills", "Plymouth, Montserrat", "Rendezvous Bay", "Montserrat Volcano Observatory"],
    "NCL": ["Nouméa", "Isle of Pines", "Lifou Island", "Amédée Lighthouse"],
    "NFK": ["Kingston, Norfolk Island", "Emily Bay", "Norfolk Island National Park", "Mount Pitt"],
    "MNP": ["Banzai Cliff", "Mount Tapochau", "Tinian", "Rota (island)"],
    "PSE": ["Church of the Nativity", "Jericho"],
    "PCN": ["Pitcairn Island", "Bounty Bay"],
    "REU": ["Piton de la Fournaise", "Cirque de Mafate", "Piton des Neiges", "Saint-Denis, Réunion"],
    "BLM": ["Gustavia", "St. Jean Beach", "Colombier Beach", "Shell Beach, Saint Barthélemy"],
    "MAF": ["Maho Beach", "Philipsburg, Sint Maarten", "Orient Bay", "Pic Paradis"],
    "SPM": ["Saint-Pierre, Saint Pierre and Miquelon", "Miquelon", "Île aux Marins"],
    "SJM": ["Longyearbyen", "Pyramiden", "Beerenberg"],
    "TKL": ["Atafu", "Nukunonu", "Fakaofo"],
    "UMI": ["Wake Island", "Midway Atoll", "Johnston Atoll"],
    "VIR": ["Magens Bay", "Trunk Bay", "Virgin Islands National Park", "Christiansted"],
    "WLF": ["Mata-Utu", "Talietumu", "Lake Lalolalo"],
    "ESH": ["El Aaiún", "Dakhla"],
}

# place name -> better Wikipedia title / Commons query
TITLE_OVERRIDES = {
    "The Baths": "The Baths (Virgin Gorda)",
    "La Soufrière": "La Soufrière (volcano)",
    "Dakhla": "Dakhla",
}
COMMONS_OVERRIDES = {
    "The Grotto": "The Grotto Christmas Island",
    "Saziley Beach": "Saziley beach Mayotte",
    "Rendezvous Bay": "Rendezvous Bay Montserrat",
    "Kaw Marshes": "Kaw marshes French Guiana",
    "Shoal Bay": "Shoal Bay Anguilla",
    "Meads Bay": "Meads Bay Anguilla",
    "Ethel Beach": "Ethel Beach Christmas Island",
    "Ofu Beach": "Ofu beach American Samoa",
    "St. Jean Beach": "Saint Jean beach Saint Barthelemy",
    "Colombier Beach": "Colombier beach Saint Barthelemy",
}


def resolve_place(name):
    """(image filename, fact) for a place name."""
    titles = []
    if name in TITLE_OVERRIDES:
        titles.append(TITLE_OVERRIDES[name])
    titles.append(name)
    for title in titles:
        fn = wiki_thumb_filename(title)
        if fn:
            return fn, fetch_fact(title)
    if name in COMMONS_OVERRIDES:
        fn = commons_search_filename(COMMONS_OVERRIDES[name])
        if fn:
            return fn, fetch_fact(name)
    fn = commons_search_filename(name)
    if fn:
        return fn, fetch_fact(name)
    return "", fetch_fact(name)


def main():
    jobs = [(c, n) for c, names in HAND.items() for n in names]
    print(f"resolving {len(jobs)} hand-curated places…", flush=True)
    resolved = {}
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(resolve_place, n): (c, n) for c, n in jobs}
        for fut in as_completed(futs):
            c, n = futs[fut]
            resolved[(c, n)] = fut.result()
    noimg = [(c, n) for (c, n), (fn, _) in resolved.items() if not fn]
    print("without image (skipped):", noimg, flush=True)
    for cca3, names in HAND.items():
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
    # Final tally of thin countries.
    countries = json.load(open(os.path.join(DATA, "countries.json")))
    existing = json.load(open(os.path.join(DATA, "places.json")))
    thin = []
    for c in countries:
        cca3 = c["cca3"]
        if cca3 in existing:
            continue
        p = os.path.join(STAGE1_DIR, cca3 + ".json")
        n = len(json.load(open(p))) if os.path.exists(p) else 0
        if n < 3:
            thin.append((cca3, n))
    print("still <3 candidates:", thin or "none", flush=True)


if __name__ == "__main__":
    main()
