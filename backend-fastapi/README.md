# 🌍 WanderHue data API — FastAPI + PostgreSQL

This service is the site's **data API**: it reads the same embedded
datasets the frontend uses (`../src/data/`) and serves them over HTTP,
so the frontend does not have to ship or search 250 countries in the
browser. It also owns **one** write model — traveller notes per country —
stored in PostgreSQL in production and in a local SQLite file for
development.

## Run it (locally, no account needed)

```bash
cd backend-fastapi
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Check it is alive: open `http://localhost:8000/api/health` — it answers
which database is in use and which dataset files loaded.

## Environment

| Variable | What it is |
| --- | --- |
| `DATABASE_URL` | PostgreSQL connection string (see below). **Empty / unset = a local SQLite file `wanderhue.db`** — the API runs fully with no account at all. |
| `PORT` | Port to listen on (default `8000`). |

Copy `.env.example` to `.env` to set these locally. Never commit a real
`.env` — it holds your database password.

## API routes

| Method | Route | What it does |
| --- | --- | --- |
| `GET` | `/api/health` | API status, database in use, datasets loaded |
| `GET` | `/api/countries` | Compact list of every country (`?region=Asia`, `?limit=`) |
| `GET` | `/api/countries/{cca3}` | One country, complete: facts + hero + places + dishes + did-you-know + people + Google Maps link |
| `GET` | `/api/search?q=` | Fast server-side search by name or capital |
| `GET` | `/api/notes?cca3=` | Traveller notes, newest first (all, or one country's) |
| `POST` | `/api/notes` | Save a note `{ cca3: "IND", text: "..." }` |
| `DELETE` | `/api/notes/{id}` | Remove one note |

## Datasets

At startup the service loads these files from `../src/data/` (paths are
resolved relative to `main.py`, so it works from any working directory):

- `countries.json` — 250 countries (facts)
- `places-full.json` — places for all countries; **falls back to
  `places.json`** (38 countries) while the data agent is still writing it
- `dishes-full.json` — dishes (226 countries); falls back to `dishes.json`
- `did-you-know.json`, `hero-images.json`, `people.json`

A missing file is **not** fatal: the service logs which files loaded and
keeps serving everything else. `/api/health` reports the load status of
every file, so you can see exactly what is live.

## Going live — a free Postgres account + backend hosting are needed

No Postgres account exists yet, so this service is **not live**. To make
it live, the student needs to:

1. Create a free Postgres database — **Neon** (<https://neon.tech>, free
   tier) or **Supabase** (<https://supabase.com>, free tier) — and copy
   its connection string. It looks like:
   `postgresql://user:password@ep-xxx.us-east-2.aws.neon.tech/wanderhue?sslmode=require`
2. Deploy this service on backend hosting with a free tier — **Render**
   (<https://render.com>) or **Railway** (<https://railway.app>):
   set `DATABASE_URL` to the string from step 1 in the hosting
   provider's environment variables, and the start command to
   `uvicorn main:app --host 0.0.0.0 --port $PORT`.
3. Set `VITE_FASTAPI_URL` to the deployed service's public URL in the
   Vercel project settings and redeploy the frontend.

Until then, the frontend works standalone on its embedded data, and this
API runs locally on SQLite for development and testing.
