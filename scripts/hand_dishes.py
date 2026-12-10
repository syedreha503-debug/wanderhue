#!/usr/bin/env python3
"""Hand-curate dishes for the countries Wikidata has no dish data for.

HAND2: cca3 -> [(dish name, one-line description)] — only dishes the
author is confident belong to that country (national dishes and
well-known staples). Images resolve via the same Wikipedia thumbnail /
Commons search path as gen_dishes_full.py. Dishes with no resolvable
image are skipped and reported as gaps (a missing dish is better than
a wrong photo). Uninhabited places (ATA, BVT, HMD, ATF, SGS, SJM,
UMI) and territories with no distinct cuisine stay empty on purpose.
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_dishes_full import resolve_dish_image, DATA, OUT

HAND2 = {
    "ASM": [("Palusami", "Taro leaves baked in coconut cream, a Samoan classic.")],
    "AIA": [("Pigeon Peas and Rice", "Rice cooked with pigeon peas, Anguilla's everyday plate.")],
    "ABW": [("Keshi Yena", "Baked Edam cheese stuffed with spiced meat.")],
    "BHS": [("Conch Fritters", "Crisp fritters of queen conch, the Bahamas' signature bite.")],
    "BMU": [("Bermuda Fish Chowder", "Dark, spicy fish soup with black rum and sherry peppers.")],
    "VGB": [("Fungi", "Cornmeal mush served with fish, a Virgin Islands staple.")],
    "BDI": [("Ugali", "Firm maize porridge, the base of Burundian meals.")],
    "BES": [("Funchi", "Cornmeal mush, Bonaire's humble everyday staple.")],
    "TCD": [("Daraba", "Peanut and vegetable stew, a Chadian home-cooked classic.")],
    "COG": [("Poulet Moambe", "Chicken simmered in palm butter sauce.")],
    "COK": [("Ika Mata", "Raw fish cured in coconut milk and lime.")],
    "CUW": [("Keshi Yena", "Baked cheese stuffed with spiced meat, Curaçao's classic.")],
    "COD": [("Pondu", "Cassava leaves stewed with palm oil and fish.")],
    "DOM": [("La Bandera", "Rice, beans and meat — the Dominican everyday flag plate."),
            ("Mangú", "Mashed plantains with onions, eggs and cheese.")],
    "SLV": [("Pupusas", "Thick corn cakes stuffed with cheese and beans.")],
    "GNQ": [("Pepesup", "Hot pepper soup with fish or meat.")],
    "ERI": [("Zigni", "Spicy beef stew scooped up with injera bread.")],
    "FRO": [("Skerpikjøt", "Wind-dried mutton, the Faroe Islands' traditional meat.")],
    "FJI": [("Kokoda", "Raw fish marinated in coconut milk and lime.")],
    "GUF": [("Bouillon d'Awara", "Palm-fruit stew, French Guiana's festive dish.")],
    "PYF": [("Poisson Cru", "Raw tuna in coconut milk and lime — Tahiti's national dish.")],
    "GAB": [("Poulet Nyembwe", "Chicken in nyembwe (palm nut) sauce — Gabon's national dish.")],
    "GMB": [("Domoda", "Peanut stew with meat, the Gambia's beloved dish.")],
    "GIB": [("Calentita", "Chickpea flatbread, Gibraltar's street-food classic.")],
    "GRL": [("Muktuk", "Whale skin and blubber, a Greenlandic traditional food.")],
    "GRD": [("Oil Down", "One-pot stew of breadfruit and salted meat — Grenada's national dish.")],
    "GUM": [("Kelaguen", "Grilled meat or fish tossed with lemon and coconut.")],
    "GGY": [("Guernsey Gâche", "Fruit bread studded with raisins and cherries.")],
    "GNB": [("Caldo de Mancarra", "Chicken stewed in peanut sauce.")],
    "HND": [("Baleadas", "Flour tortillas folded around beans, cheese and cream.")],
    "IMN": [("Queenies", "Sweet Manx scallops, the Isle of Man's pride.")],
    "KIR": [("Palusami", "Taro leaves in coconut cream, a Kiribati feast dish.")],
    "UNK": [("Flia", "Layered pancake brushed with cream, Kosovo's festive classic.")],
    "KWT": [("Machboos", "Fragrant spiced rice with meat, Kuwait's celebratory classic.")],
    "LAO": [("Larb", "Minced meat salad with herbs and lime — Laos' national dish.")],
    "LSO": [("Motoho", "Fermented sorghum porridge, Lesotho's traditional staple.")],
    "LIE": [("Käsknöpfle", "Soft cheese dumplings, Liechtenstein's national dish.")],
    "LUX": [("Judd mat Gaardebounen", "Smoked pork with broad beans — Luxembourg's national dish.")],
    "MAC": [("Macanese African Chicken", "Chicken in spicy coconut-peanut sauce, Macau's fusion classic.")],
    "MWI": [("Nsima", "Stiff maize porridge, Malawi's national dish.")],
    "MDV": [("Mas Huni", "Tuna and coconut breakfast, the Maldives' morning classic.")],
    "MTQ": [("Colombo", "Curried meat with lime and spices, Martinique's signature stew.")],
    "MRT": [("Thieboudienne", "Fish and rice in tomato sauce — Mauritania's national dish.")],
    "MYT": [("Mataba", "Cassava leaves in coconut milk, Mayotte's home dish.")],
    "MSR": [("Goat Water", "Hearty goat stew — Montserrat's national dish.")],
    "MOZ": [("Matapa", "Cassava leaves in peanut sauce — Mozambique's national dish.")],
    "NAM": [("Kapana", "Flame-grilled street meat, Namibia's favourite barbecue.")],
    "NRU": [("Coconut Fish", "Fresh fish baked in coconut cream, Nauru's island classic.")],
    "NCL": [("Bougna", "Meat and yam steamed in banana leaves — New Caledonia's feast dish.")],
    "NIU": [("Takihi", "Taro and pawpaw pudding baked in coconut cream.")],
    "MNP": [("Kelaguen", "Grilled meat tossed with lemon, chilli and coconut.")],
    "OMN": [("Shuwa", "Lamb slow-cooked underground for a day — Oman's national dish.")],
    "PSE": [("Musakhan", "Sumac chicken on flatbread — Palestine's national dish.")],
    "PNG": [("Mumu", "Meat and vegetables slow-cooked in an earth oven.")],
    "QAT": [("Machboos", "Fragrant spiced rice with meat, Qatar's celebratory classic.")],
    "RWA": [("Isombe", "Cassava leaves stewed with peanut butter.")],
    "BLM": [("Accras", "Crisp salt-cod fritters, a French Caribbean favourite.")],
    "SHN": [("St Helena Fishcakes", "Crisp fishcakes, St Helena's island classic.")],
    "LCA": [("Callaloo", "Leafy green soup, a Saint Lucian home-cooked classic.")],
    "MAF": [("Johnny Cakes", "Fried cornmeal cakes, a St Martin street-food staple.")],
    "SMR": [("Torta Tre Monti", "Layered chocolate wafer cake named for San Marino's towers.")],
    "SAU": [("Kabsa", "Fragrant spiced rice with meat — Saudi Arabia's national dish.")],
    "SXM": [("Johnny Cakes", "Fried cornmeal cakes, a Sint Maarten street-food staple.")],
    "SLB": [("Poi", "Fermented taro pudding, a Solomon Islands staple.")],
    "SOM": [("Bariis Iskukaris", "Spiced basmati rice with meat — Somalia's national dish.")],
    "SSD": [("Kisra", "Thin sorghum flatbread, South Sudan's everyday bread.")],
    "SDN": [("Asida", "Soft wheat porridge served with stew.")],
    "STP": [("Calulu", "Fish stewed with okra — São Tomé and Príncipe's national dish.")],
    "TLS": [("Batar Da'an", "Corn, mung beans and pumpkin — Timor-Leste's staple dish.")],
    "TKL": [("Palusami", "Taro leaves in coconut cream, a Tokelau feast dish.")],
    "TON": [("Lu Pulu", "Corned beef wrapped in taro leaves — Tonga's national dish.")],
    "TKM": [("Plov", "Saffron rice with meat and carrots — Turkmen plov.")],
    "TCA": [("Conch Fritters", "Crisp queen conch fritters, Turks and Caicos' signature bite.")],
    "TUV": [("Palusami", "Taro leaves in coconut cream, Tuvalu's feast dish.")],
    "VIR": [("Fungi", "Cornmeal mush served with fish, a Virgin Islands staple.")],
    "VUT": [("Laplap", "Grated yam or banana baked in leaves — Vanuatu's national dish.")],
    "WLF": [("Palusami", "Taro leaves in coconut cream, a Wallis and Futuna feast dish.")],
    "ESH": [("Couscous", "Steamed semolina with vegetables and meat, the Sahrawi staple.")],
    "YEM": [("Saltah", "Meat and vegetable stew with fenugreek — Yemen's national dish.")],
    "ZMB": [("Nshima", "Stiff maize porridge, Zambia's national dish.")],
    "KNA": [("Conkies", "Steamed cornmeal pudding with pumpkin and raisins.")],
    "VCT": [("Callaloo", "Leafy green soup, a Vincentian home-cooked classic.")],
}


def main():
    countries = json.load(open(os.path.join(DATA, "countries.json")))
    out = json.load(open(OUT))
    jobs = [(c, n, d) for c, ds in HAND2.items() for n, d in ds]
    print(f"resolving images for {len(jobs)} hand-curated gap dishes…",
          flush=True)
    resolved = {}
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(resolve_dish_image, n): (c, n, d)
                for c, n, d in jobs}
        for fut in as_completed(futs):
            c, n, d = futs[fut]
            resolved[(c, n)] = fut.result()
    noimg = [(c, n) for (c, n), v in resolved.items() if not v]
    print("without image (skipped):", noimg, flush=True)
    added = 0
    for cca3, dishes in HAND2.items():
        lst = out.get(cca3, [])
        for name, desc in dishes:
            if any(x["n"].lower() == name.lower() for x in lst):
                continue
            fn = resolved.get((cca3, name), "")
            if fn and len(lst) < 2:
                lst.append({"n": name, "i": fn, "d": desc})
                added += 1
        if lst:
            out[cca3] = lst
    blob = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(blob)
    total = sum(len(v) for v in out.values())
    print(f"WROTE {OUT}: {len(blob.encode())} bytes, {len(out)} "
          f"countries, {total} dishes (+{added} hand-curated)", flush=True)
    missing = [c["cca3"] for c in countries if c["cca3"] not in out]
    print("countries STILL with no dish:", missing, flush=True)


if __name__ == "__main__":
    main()
