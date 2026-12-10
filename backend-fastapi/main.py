"""WanderHue data API — FastAPI + SQLAlchemy.

This is the site's DATA API: it reads the same embedded datasets the
frontend uses (in ../src/data/) and serves them over HTTP, so the
frontend does not have to ship or search 250 countries in the browser.

It also owns ONE write model — traveller notes per country — stored in
PostgreSQL in production (Neon / Supabase) and in a local SQLite file
for development, so it runs with no account at all.

Run it (from this folder):
    pip install -r requirements.txt
    uvicorn main:app --reload --port 8000

Environment (see .env.example):
    DATABASE_URL   PostgreSQL connection string, e.g.
                   postgresql://user:password@host:5432/wanderhue
                   Empty / unset = local SQLite file ./wanderhue.db
    PORT           Port to listen on (default 8000)
"""

import json
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import Base, SessionLocal, engine, is_postgres
from models import Note

log = logging.getLogger("wanderhue")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

app = FastAPI(title="WanderHue data API", version="1.0.0")

# Let the React dev server (a different origin) call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Dataset loading — the embedded JSON files in ../src/data/.
# The data agent is still writing places-full.json, so a missing file is
# NOT fatal: we log it, fall back to the smaller file where one exists,
# and keep serving everything else.
# ---------------------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parent.parent / "src" / "data"

DATA_STATUS = {}  # filename -> "loaded (n)" or "missing, using fallback"


def _load_json(filename, fallback=None):
    """Load one JSON file. Returns its data, or the fallback's data, or {} / []."""
    path = DATA_DIR / filename
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            count = len(data) if hasattr(data, "__len__") else "?"
            DATA_STATUS[filename] = f"loaded ({count} entries)"
            log.info("Loaded %s: %s entries", filename, count)
            return data
        except Exception as exc:  # corrupt file — fall through to the fallback
            log.warning("Could not read %s (%s), trying fallback.", filename, exc)
    else:
        log.warning("%s not found yet, trying fallback.", filename)

    if fallback:
        DATA_STATUS[filename] = f"missing, using {fallback} instead"
        return _load_json(fallback)
    DATA_STATUS[filename] = "missing, no fallback"
    return {} if filename.endswith(".json") else None


# countries.json: list of 250 country facts.
COUNTRIES = _load_json("countries.json", fallback=None) or []
# places-full.json (all countries) falls back to places.json (38 countries).
PLACES = _load_json("places-full.json", fallback="places.json") or {}
# dishes-full.json (226 countries) falls back to dishes.json (38 countries).
DISHES = _load_json("dishes-full.json", fallback="dishes.json") or {}
DID_YOU_KNOW = _load_json("did-you-know.json", fallback=None) or {}
HERO_IMAGES = _load_json("hero-images.json", fallback=None) or {}
PEOPLE = _load_json("people.json", fallback=None) or {}

# Fast lookups by 3-letter code, e.g. "IND".
BY_CCA3 = {c.get("cca3", "").upper(): c for c in COUNTRIES if c.get("cca3")}


def _flag_url(country):
    """Every country shows its flag from flagcdn.com (verified loading)."""
    cca2 = (country.get("cca2") or "").lower()
    return f"https://flagcdn.com/w320/{cca2}.png" if cca2 else ""


def compact_country(country):
    """The short shape used by the country list: facts only, no extras."""
    return {
        "cca3": country.get("cca3"),
        "name": country.get("name"),
        "capital": country.get("capital"),
        "region": country.get("region"),
        "subregion": country.get("subregion"),
        "population": country.get("population"),
        "area": country.get("area"),
        "languages": country.get("languages") or [],
        "currencies": country.get("currencies") or [],
        "continents": country.get("continents") or [],
        "maps": country.get("maps"),
        "flag": _flag_url(country),
    }


def full_country(country):
    """Everything the country page shows, in the client's order:
    hero picture, places, dishes, facts, did-you-know, people, Maps link."""
    code = country.get("cca3", "").upper()
    return {
        **compact_country(country),
        "hero": HERO_IMAGES.get(code),
        "places": PLACES.get(code, []),
        "dishes": DISHES.get(code, []),
        "didYouKnow": DID_YOU_KNOW.get(code),
        "people": PEOPLE.get(code),
    }


# ---------------------------------------------------------------------------
# Database — traveller notes (model lives in models.py).
# Tables are created on startup.
# ---------------------------------------------------------------------------
Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class NoteIn(BaseModel):
    cca3: str = Field(..., min_length=3, max_length=3, description='e.g. "IND"')
    text: str = Field(..., min_length=1, max_length=2000)


class NoteOut(BaseModel):
    id: int
    cca3: str
    text: str
    created_at: str | None = None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health():
    """Is the API up, which database is it using, and what data loaded?"""
    return {
        "status": "ok",
        "database": "postgres" if is_postgres() else "sqlite (local file)",
        "datasets": DATA_STATUS,
        "countries": len(COUNTRIES),
    }


@app.get("/api/countries")
def list_countries(region: str | None = None, limit: int = 250):
    """Compact list of every country (facts only). ?region=Asia filters,
    ?limit= caps how many come back."""
    countries = COUNTRIES
    if region:
        countries = [c for c in countries if (c.get("region") or "").lower() == region.lower()]
    return [compact_country(c) for c in countries[: max(0, limit)]]


@app.get("/api/countries/{cca3}")
def get_country(cca3: str):
    """One country, complete: facts + hero + places + dishes +
    did-you-know + people + Google Maps link."""
    country = BY_CCA3.get(cca3.upper())
    if not country:
        raise HTTPException(status_code=404, detail=f"No country with code {cca3.upper()}.")
    return full_country(country)


@app.get("/api/search")
def search(q: str = "", limit: int = 20):
    """Fast server-side search by country name or capital.
    ?q=india -> [{ cca3, name, capital, ... }, ...] (compact shape)."""
    query = (q or "").strip().lower()
    if not query:
        return []
    matches = [
        c
        for c in COUNTRIES
        if query in (c.get("name") or "").lower()
        or query in (c.get("capital") or "").lower()
    ]
    return [compact_country(c) for c in matches[: max(0, limit)]]


@app.get("/api/notes")
def list_notes(cca3: str | None = None, db: Session = Depends(get_db)):
    """All traveller notes, newest first. ?cca3=IND shows one country's."""
    query = db.query(Note).order_by(Note.id.desc())
    if cca3:
        query = query.filter(Note.cca3 == cca3.upper())
    return [
        {"id": n.id, "cca3": n.cca3, "text": n.text,
         "created_at": n.created_at.isoformat() if n.created_at else None}
        for n in query.all()
    ]


@app.post("/api/notes", status_code=201)
def create_note(note: NoteIn, db: Session = Depends(get_db)):
    """Save a traveller note on a country. Body: { cca3: "IND", text: "..." }"""
    if note.cca3.upper() not in BY_CCA3:
        raise HTTPException(status_code=400, detail=f"No country with code {note.cca3.upper()}.")
    row = Note(cca3=note.cca3.upper(), text=note.text.strip())
    db.add(row)
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "cca3": row.cca3,
        "text": row.text,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


@app.delete("/api/notes/{note_id}")
def delete_note(note_id: int, db: Session = Depends(get_db)):
    """Remove one traveller note by its id."""
    row = db.query(Note).filter(Note.id == note_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Note not found.")
    db.delete(row)
    db.commit()
    return {"message": "Note removed.", "id": note_id}
