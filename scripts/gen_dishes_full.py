#!/usr/bin/env python3
"""Build src/data/dishes-full.json — dishes for EVERY country.

  - Top 40 most-visited countries: hand-curated 3-4 real dishes each
    (TOP40 below, with one-line descriptions written from knowledge).
    The already-embedded dish from src/data/dishes.json is kept first
    where one exists, then hand-curated extras to reach 4 total.
  - Every other country: Wikidata SPARQL — items instance of dish
    (Q746549) with country of origin P495 = the country, P18 image,
    ORDER BY sitelinks DESC, LIMIT 10; take up to 2. Description is
    the first sentence of the dish's Wikipedia summary (~80 chars),
    else the Wikidata description.
  - Images: hand-curated dishes resolve via the Wikipedia REST
    summary thumbnail (Commons file -> filename); SPARQL dishes use
    their real P18 filename. Everything is HEAD-verified later by
    verify_images.py.

Format: {CCA3: [{n, i, d}, ...]} — a LIST per country (the old
dishes.json holds a single object per country; the rebuild spec wants
up to 3-4 dishes per country, so the frontend reads a list).
Checkpoints under /tmp/dishes_sparql/<CCA3>.json.
"""
import json
import os
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

UA = {"User-Agent": "WanderHue/1.0 (student project)"}
DATA = "/home/hatch/workspace/wanderhue/src/data"
OUT = os.path.join(DATA, "dishes-full.json")
SP_DIR = "/home/hatch/workspace/wanderhue/scripts/_cache/dishes_sparql"

# cca3 -> [(dish name, one-line description), ...] — extras on top of
# the embedded dish (if any). Only real, well-known dishes.
TOP40 = {
    "FRA": [("Ratatouille", "Provençal stew of aubergine, courgette and tomato."),
            ("Croissant", "Flaky, buttery pastry — France's breakfast icon."),
            ("Boeuf Bourguignon", "Beef slow-braised in red wine with mushrooms.")],
    "USA": [("Apple Pie", "Sweet apple filling in a flaky crust, served warm."),
            ("Barbecue Ribs", "Slow-smoked pork ribs with sticky barbecue sauce."),
            ("Clam Chowder", "Creamy New England soup of clams and potatoes.")],
    "ITA": [("Pasta Carbonara", "Spaghetti with egg, pecorino, guanciale and pepper."),
            ("Risotto", "Creamy slow-stirred rice, often with mushrooms or saffron."),
            ("Gelato", "Dense, silky Italian ice cream in endless flavours.")],
    "ESP": [("Gazpacho", "Chilled tomato soup, bright and refreshing."),
            ("Tortilla Española", "Thick potato and egg omelette, served in wedges."),
            ("Churros", "Crisp fried dough sticks dipped in thick chocolate.")],
    "JPN": [("Ramen", "Slurpable noodles in rich broth with toppings."),
            ("Tempura", "Light, crisp-battered prawns and vegetables."),
            ("Okonomiyaki", "Savoury cabbage pancake, grilled and sauced.")],
    "IND": [("Biryani", "Fragrant spiced rice layered with meat or vegetables."),
            ("Masala Dosa", "Crisp rice crêpe filled with spiced potatoes."),
            ("Samosa", "Crisp pastry triangle stuffed with spiced filling.")],
    "GBR": [("Shepherd's Pie", "Minced lamb topped with fluffy mashed potato."),
            ("Full English Breakfast", "Eggs, bacon, sausage, beans and toast on one plate."),
            ("Sunday Roast", "Roast meat with potatoes, veg and Yorkshire pudding.")],
    "DEU": [("Schnitzel", "Thin breaded pork cutlet, fried crisp and golden."),
            ("Bratwurst", "Grilled pork sausage, a street-food classic."),
            ("Pretzel", "Soft, salty twisted bread, best with mustard.")],
    "THA": [("Tom Yum Goong", "Hot and sour prawn soup with lemongrass."),
            ("Green Curry", "Creamy coconut curry with Thai basil and chilli."),
            ("Mango Sticky Rice", "Sweet mango over warm coconut sticky rice.")],
    "CHN": [("Dumplings", "Steamed or fried parcels of meat and vegetables."),
            ("Kung Pao Chicken", "Spicy stir-fried chicken with peanuts and chilli."),
            ("Hot Pot", "Simmering broth where diners cook their own feast.")],
    "MEX": [("Guacamole", "Creamy mashed avocado with lime and chilli."),
            ("Enchiladas", "Tortillas rolled around filling, baked in sauce."),
            ("Mole Poblano", "Rich chocolate-chilli sauce over chicken.")],
    "TUR": [("Baklava", "Layered filo pastry with nuts and honey syrup."),
            ("Turkish Delight", "Soft, sugary cubes dusted and delicately flavoured."),
            ("Pide", "Boat-shaped flatbread topped with cheese or meat.")],
    "GRC": [("Souvlaki", "Char-grilled meat skewers with pita and tzatziki."),
            ("Greek Salad", "Tomato, cucumber, olives and feta, simply dressed."),
            ("Spanakopita", "Crisp filo pie filled with spinach and feta.")],
    "EGY": [("Ful Medames", "Slow-cooked fava beans with olive oil and lemon."),
            ("Molokhia", "Leafy green soup, a beloved home-cooked classic."),
            ("Hawawshi", "Spiced minced meat baked inside crispy bread.")],
    "BRA": [("Pão de Queijo", "Warm, chewy cheese bread, gluten-free."),
            ("Brigadeiro", "Chocolate fudge balls rolled in sprinkles."),
            ("Moqueca", "Fish stewed in coconut milk, tomato and coriander.")],
    "AUS": [("Lamington", "Sponge cake coated in chocolate and coconut."),
            ("Pavlova", "Crisp meringue piled with cream and fruit."),
            ("Barramundi", "Mild white fish, grilled or pan-fried.")],
    "CAN": [("Butter Tarts", "Sweet, gooey pastry tarts with a flaky crust."),
            ("Nanaimo Bars", "No-bake bars of chocolate, custard and coconut."),
            ("Tourtière", "Spiced pork pie, a French-Canadian festive classic.")],
    "NLD": [("Bitterballen", "Crisp fried balls of creamy beef ragout."),
            ("Stamppot", "Mashed potato mixed with kale and sausage."),
            ("Poffertjes", "Tiny fluffy pancakes with butter and sugar.")],
    "CHE": [("Rösti", "Crisp golden potato cake, fried in butter."),
            ("Raclette", "Melted cheese scraped over potatoes and pickles."),
            ("Zürcher Geschnetzeltes", "Sliced veal in creamy mushroom sauce.")],
    "AUT": [("Sachertorte", "Rich chocolate cake with apricot jam."),
            ("Apfelstrudel", "Flaky pastry wrapped around spiced apples."),
            ("Tafelspitz", "Boiled beef with horseradish and potatoes.")],
    "PRT": [("Pastel de Nata", "Warm custard tart with crisp flaky pastry."),
            ("Francesinha", "Hearty layered sandwich smothered in beer sauce."),
            ("Caldo Verde", "Comforting kale and potato soup.")],
    "ARE": [("Shawarma", "Spiced meat shaved off the spit into flatbread."),
            ("Luqaimat", "Crisp honey-soaked dumplings, sweet and golden."),
            ("Harees", "Slow-cooked wheat and meat porridge, silky and mild.")],
    "IDN": [("Satay", "Grilled meat skewers with peanut sauce."),
            ("Rendang", "Beef slow-braised in coconut and spices until tender."),
            ("Gado-Gado", "Vegetables and egg under creamy peanut sauce.")],
    "KOR": [("Kimchi", "Spicy fermented cabbage, served with everything."),
            ("Bulgogi", "Sweet-savoury marinated grilled beef."),
            ("Tteokbokki", "Chewy rice cakes in spicy gochujang sauce.")],
    "VNM": [("Bánh Mì", "Crusty baguette stuffed with meats and pickles."),
            ("Gỏi Cuốn", "Fresh rice-paper rolls with prawns and herbs."),
            ("Bún Chả", "Grilled pork with vermicelli and fresh herbs.")],
    "NZL": [("Pavlova", "Crisp meringue piled with cream and kiwifruit."),
            ("Hāngī", "Meat and vegetables slow-cooked in an earth oven."),
            ("Green-Lipped Mussels", "Plump mussels, steamed or baked."),
            ("Hokey Pokey Ice Cream", "Vanilla ice cream studded with honeycomb toffee.")],
    "MYS": [("Nasi Lemak", "Coconut rice with sambal, egg and anchovies."),
            ("Laksa", "Spicy noodle soup with coconut or tamarind broth."),
            ("Char Kway Teow", "Smoky stir-fried flat noodles with prawns."),
            ("Roti Canai", "Flaky flatbread, torn and dipped in curry.")],
    "SGP": [("Hainanese Chicken Rice", "Silky poached chicken over fragrant rice."),
            ("Laksa", "Spicy coconut noodle soup with prawns."),
            ("Chilli Crab", "Mud crab in sweet, spicy tomato sauce."),
            ("Kaya Toast", "Toast with coconut jam and soft-boiled eggs.")],
    "PHL": [("Adobo", "Chicken or pork braised in soy, vinegar and garlic."),
            ("Sinigang", "Sour tamarind soup with meat and vegetables."),
            ("Lechon", "Whole roast pig with shatteringly crisp skin."),
            ("Halo-Halo", "Shaved ice dessert with jellies, beans and ube.")],
    "CZE": [("Svíčková", "Beef in creamy vegetable sauce with dumplings."),
            ("Goulash", "Rich beef stew served with bread dumplings."),
            ("Trdelník", "Sweet chimney cake rolled in sugar and cinnamon."),
            ("Knedlíky", "Soft bread dumplings, the side dish to everything.")],
    "HUN": [("Goulash", "Paprika-rich beef soup, Hungary's signature dish."),
            ("Lángos", "Deep-fried flatbread with sour cream and cheese."),
            ("Chicken Paprikash", "Chicken in creamy paprika sauce with dumplings."),
            ("Dobos Torte", "Layered sponge and chocolate buttercream cake.")],
    "POL": [("Pierogi", "Dumplings stuffed with potato, cheese or meat."),
            ("Bigos", "Hearty stew of sauerkraut, cabbage and meats."),
            ("Żurek", "Sour rye soup served in a bread bowl."),
            ("Kotlet Schabowy", "Breaded pork cutlet, Poland's everyday classic.")],
    "HRV": [("Peka", "Meat and vegetables slow-baked under an iron bell."),
            ("Ćevapi", "Grilled minced-meat fingers with flatbread."),
            ("Brodet", "Fisherman's stew of mixed fish and tomato."),
            ("Fritule", "Tiny fried dough balls with rum and raisins.")],
    "MAR": [("Tagine", "Slow-cooked stew named for its clay pot."),
            ("Couscous", "Fluffy semolina with vegetables and meat."),
            ("Pastilla", "Crisp pastry pie of pigeon or chicken and almonds."),
            ("Harira", "Tomato and lentil soup, the Ramadan classic.")],
    "ISR": [("Falafel", "Crisp chickpea fritters in pita with salad."),
            ("Hummus", "Silky chickpea dip with olive oil and pita."),
            ("Shakshuka", "Eggs poached in spiced tomato and pepper sauce."),
            ("Sabich", "Pita stuffed with fried aubergine, egg and tahini.")],
    "ZAF": [("Bobotie", "Spiced minced meat baked under an egg topping."),
            ("Bunny Chow", "Curry served in a hollowed-out loaf of bread."),
            ("Biltong", "Air-dried cured meat, South Africa's snack."),
            ("Braai", "Charcoal barbecue — a whole way of life.")],
    "PER": [("Ceviche", "Raw fish cured in lime juice with onion and chilli."),
            ("Lomo Saltado", "Stir-fried beef with chips and rice."),
            ("Aji de Gallina", "Shredded chicken in creamy yellow chilli sauce."),
            ("Causa", "Layered potato terrine with avocado and tuna.")],
    "CHL": [("Empanada", "Baked pastry stuffed with beef, onion and egg."),
            ("Pastel de Choclo", "Corn pie layered over minced beef and chicken."),
            ("Cazuela", "Hearty soup of meat, pumpkin and corn."),
            ("Completo", "Loaded hot dog with tomato, avocado and mayo.")],
    "COL": [("Arepa", "Grilled corn cake, split and filled."),
            ("Bandeja Paisa", "A feast plate of beans, rice, meat and plantain."),
            ("Ajiaco", "Thick chicken and potato soup with corn."),
            ("Sancocho", "Slow-simmered soup of meat, plantain and yuca.")],
    "KEN": [("Nyama Choma", "Char-grilled meat, Kenya's barbecue favourite."),
            ("Ugali", "Firm maize porridge, the base of every meal."),
            ("Pilau", "Fragrant spiced rice with meat, coastal-style."),
            ("Sukuma Wiki", "Sautéed collard greens with onion and tomato.")],
}


def get_json(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def wiki_thumb_filename(title):
    """Commons filename for a dish's Wikipedia thumbnail, or ''."""
    slug = urllib.parse.quote(title.replace(" ", "_"), safe="_")
    url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + slug
    try:
        d = get_json(url, timeout=15)
    except Exception:
        return ""
    if d.get("type") == "disambiguation":
        return ""
    thumb = (d.get("thumbnail") or {}).get("source", "")
    # Thumbnail host is thumb.wikimedia.org (older docs say
    # upload.wikimedia.org) and the URL carries a ?utm_... query.
    m = re.match(r"https://(?:upload|thumb)\.wikimedia\.org/wikipedia/"
                 r"commons/thumb/[0-9a-f]/[0-9a-f]{2}/([^/]+)/", thumb)
    if not m:
        return ""
    # Store with %20 for spaces (underscores -> space, then quote),
    # matching the convention in places.json / dishes.json.
    fn = urllib.parse.unquote(m.group(1)).replace("_", " ")
    return urllib.parse.quote(fn, safe="")


TITLE_OVERRIDES = {
    "Causa": "Causa limeña",
    "Molokhia": "Mulukhiyah",
    "Brodet": "Brudet",
    "Aji de Gallina": "Ají de gallina",
    "Bandeja Paisa": "Bandeja paisa",
    "Peka": "Sač",  # peka is cooked under a sač; the Sač article photo shows it
    "Pigeon Peas and Rice": "Rice and peas",
    "Macanese African Chicken": "African chicken",
}

# Dishes whose Wikipedia title resolves to the wrong thing — skip the
# article path entirely and use a Commons media search instead.
COMMONS_QUERY = {
    "Fritule": "fritule",
    "Knedlíky": "knedlíky",
    "St Helena Fishcakes": "fishcakes",
    "Batar Da'an": "batar daan",
    "Colombo": "colombo de poulet",  # "Colombo" alone resolves to the city
    "Poi": "poi hawaii",  # "Poi" alone is a disambiguation page
}


def commons_search_filename(query):
    """First Commons image file matching the dish name (media search)."""
    url = ("https://commons.wikimedia.org/w/api.php?action=query"
           "&list=search&srsearch=" + urllib.parse.quote(query) +
           "&srnamespace=6&srlimit=5&format=json&formatversion=2")
    try:
        d = get_json(url, timeout=15)
    except Exception:
        return ""
    for hit in (d.get("query") or {}).get("search", []):
        title = hit["title"]
        if title.lower().startswith("file:"):
            fn = title[5:]
            if fn.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                return urllib.parse.quote(fn.replace("_", " "), safe="")
    return ""


def resolve_dish_image(name):
    if name in COMMONS_QUERY:
        return commons_search_filename(COMMONS_QUERY[name])
    titles = []
    if name in TITLE_OVERRIDES:
        titles.append(TITLE_OVERRIDES[name])
    titles += [name, name + " (food)", name + " (dish)"]
    for title in titles:
        fn = wiki_thumb_filename(title)
        if fn:
            return fn
    return commons_search_filename(name)


def sparql_dishes(qid):
    # Subclass path: most dishes are instance of a *kind* of dish
    # (soup, stew, rice dish…) rather than of dish Q746549 directly —
    # the direct query returns nothing for most countries. The P495
    # join keeps the result set small, so the subclass path is fast
    # here (3-13 s) unlike in the places query.
    q = """SELECT DISTINCT ?dish ?dishLabel ?image ?desc ?links WHERE {
  ?dish wdt:P31/wdt:P279* wd:Q746549 .
  ?dish wdt:P495 wd:%s .
  ?dish wdt:P18 ?image .
  ?dish wikibase:sitelinks ?links .
  OPTIONAL { ?dish schema:description ?desc . FILTER(LANG(?desc) = "en") }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}
ORDER BY DESC(?links)
LIMIT 10""" % qid
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode(
        {"query": q, "format": "json"})
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)


def filepart(url):
    m = re.search(r"Special:FilePath/(.+)$", url)
    return m.group(1) if m else url


ABBR = {"St", "Mr", "Mrs", "Ms", "Dr", "Mt", "Ave", "Blvd", "No",
        "Vol", "Capt", "Lt", "Gen", "Sen", "Prof"}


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
        return sent
    cut = sent[:80].rsplit(" ", 1)[0]
    return cut + "." if not cut.endswith(".") else cut


def dish_desc(name, fallback):
    slug = urllib.parse.quote(name.replace(" ", "_"), safe="_")
    url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + slug
    try:
        d = get_json(url, timeout=15)
        if d.get("type") != "disambiguation" and d.get("extract"):
            return first_sentence(d["extract"])
    except Exception:
        pass
    return (fallback or "")[:80]


def fetch_sparql_country(args):
    cca3, qid = args
    path = os.path.join(SP_DIR, cca3 + ".json")
    if os.path.exists(path):
        return cca3, json.load(open(path)), True
    for attempt in range(3):
        try:
            d = sparql_dishes(qid)
            out, seen = [], set()
            for b in d["results"]["bindings"]:
                name = b["dishLabel"]["value"]
                if re.match(r"^Q\d+$", name) or name in seen:
                    continue
                seen.add(name)
                out.append({
                    "n": name,
                    "i": filepart(b["image"]["value"]),
                    "desc": (b.get("desc") or {}).get("value", ""),
                })
            json.dump(out, open(path, "w"), ensure_ascii=False)
            return cca3, out, False
        except Exception as e:
            print(f"  {cca3} dishes: attempt {attempt+1} failed ({e})",
                  flush=True)
            time.sleep(8 * (attempt + 1))
    print(f"  {cca3} dishes: FAILED after 3 attempts", flush=True)
    return cca3, [], False


def main():
    os.makedirs(SP_DIR, exist_ok=True)
    countries = json.load(open(os.path.join(DATA, "countries.json")))
    qids = json.load(open("/home/hatch/workspace/wanderhue/scripts/_cache/qids.json"))
    qids["UNK"] = "Q1246"
    embedded = json.load(open(os.path.join(DATA, "dishes.json")))

    # 1. Hand-curated top 40: resolve images in parallel.
    jobs = []
    for cca3, dishes in TOP40.items():
        for name, desc in dishes:
            jobs.append((cca3, name, desc))
    print(f"resolving images for {len(jobs)} hand-curated dishes…",
          flush=True)
    resolved = {}
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(resolve_dish_image, name): (cca3, name, desc)
                for cca3, name, desc in jobs}
        done = 0
        for fut in as_completed(futs):
            cca3, name, desc = futs[fut]
            resolved[(cca3, name)] = fut.result()
            done += 1
            if done % 40 == 0:
                print(f"  {done}/{len(jobs)}", flush=True)
    noimg = [k for k, v in resolved.items() if not v]
    print("hand-curated dishes without image:", len(noimg), noimg,
          flush=True)

    out = {}
    for cca3, dishes in TOP40.items():
        lst = []
        if cca3 in embedded:
            e = embedded[cca3]
            lst.append({"n": e["n"], "i": e["i"], "d": e["d"]})
        for name, desc in dishes:
            if any(x["n"].lower() == name.lower() for x in lst):
                continue
            fn = resolved.get((cca3, name), "")
            if fn:
                lst.append({"n": name, "i": fn, "d": desc})
        out[cca3] = lst[:4]

    # 2. SPARQL dishes for countries that still have <2 dishes in the
    #    existing dishes-full.json (fresh subclass query — the old
    #    direct-instance checkpoints are stale for these countries).
    base = {}
    if os.path.exists(OUT):
        base = json.load(open(OUT))
    # Keep everything the existing file already has (the merge bug in
    # the previous run dropped countries that needed no top-up).
    for cca3, lst in base.items():
        if cca3 not in out:
            out[cca3] = lst
    todo = [(c["cca3"], qids[c["cca3"]]) for c in countries
            if c["cca3"] not in TOP40 and c["cca3"] in qids
            and len(base.get(c["cca3"], [])) < 2]
    for cca3, _ in todo:
        p = os.path.join(SP_DIR, cca3 + ".json")
        if os.path.exists(p):
            os.remove(p)
    print(f"SPARQL dishes for {len(todo)} countries…", flush=True)
    sparql_res = {}
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(fetch_sparql_country, a): a[0] for a in todo}
        done = 0
        for fut in as_completed(futs):
            cca3, dishes, cached = fut.result()
            sparql_res[cca3] = dishes
            done += 1
            if done % 50 == 0:
                print(f"  {done}/{len(todo)}", flush=True)

    # 3. Descriptions for SPARQL dishes (Wikipedia first sentence),
    #    in parallel; then assemble.
    desc_jobs = []
    for cca3, dishes in sparql_res.items():
        for dish in dishes[:2]:
            desc_jobs.append((cca3, dish))
    print(f"fetching descriptions for {len(desc_jobs)} SPARQL dishes…",
          flush=True)
    descs = {}
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(dish_desc, d["n"], d["desc"]): (c, d["n"])
                for c, d in desc_jobs}
        for fut in as_completed(futs):
            cca3, name = futs[fut]
            descs[(cca3, name)] = fut.result()

    for cca3, dishes in sparql_res.items():
        # Start from what the existing file already has for this
        # country (embedded dish and/or earlier SPARQL dish), then top
        # up to 2 with the fresh subclass results.
        lst = list(base.get(cca3, []))
        if cca3 in embedded and cca3 not in TOP40 and not lst:
            e = embedded[cca3]
            lst.append({"n": e["n"], "i": e["i"], "d": e["d"]})
        for dish in dishes:
            if len(lst) >= 2:
                break
            if any(x["n"].lower() == dish["n"].lower() for x in lst):
                continue
            lst.append({"n": dish["n"], "i": dish["i"],
                        "d": descs.get((cca3, dish["n"]),
                                       dish["desc"][:80])})
        if lst:
            out[cca3] = lst

    blob = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(blob)
    total = sum(len(v) for v in out.values())
    print(f"WROTE {OUT}: {len(blob.encode())} bytes, {len(out)} "
          f"countries, {total} dishes", flush=True)
    missing = [c["cca3"] for c in countries if c["cca3"] not in out]
    print("countries with NO dish:", missing, flush=True)
    one = [c for c, v in out.items() if len(v) < 2]
    print("countries with only 1 dish:", len(one), flush=True)


if __name__ == "__main__":
    main()
