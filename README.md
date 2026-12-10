# 🌍 WanderHue — Every Country on Earth

A travel journal, rebuilt from scratch. One single list of **all 250
countries**, grouped by continent — tap a country to see its famous
place, its tourist places, its dishes, the people at work, the facts
(last), one thing you never knew, and a Google Maps link. No world
map, no filters, no live data calls that can fail: the four big
datasets (countries, places, dishes, did-you-know facts) live on the
**wanderhue-data** Vercel project as `.gz` files and are fetched at
startup (`src/lib/runtime-data.js`); if that fetch ever fails, the app
falls back silently to the small embedded files and simply hides the
missing sections — no error state, no "try again", ever. Flag images
come from **flagcdn.com**, place/dish photos from **Wikimedia Commons**
(and a few Pinterest heroes). Nothing is invented: every figure comes
from a real source (mledoze/countries data + World Bank populations).

## ✨ Features

- 🔍 **Search** countries by name or capital (instant — the full list loads once)
- 🌍 **Filter by continent**, with a live count on every chip
- 🃏 **Country cards**: flag, capital, population, region, continent badge
- 📖 **Detail panel**: flag + description, languages, currencies, area,
  timezones, driving side, neighbouring countries, Google Maps link
- 💭 **Dream Trips**: heart any country to save it, add a note
  ("why I want to go"), view and remove saved trips
- 🎲 **Surprise me**: open a random country
- ↕️ **Sort** by name, population or area
- 🌙 **Dark mode** (saved in the browser)
- 📱 Responsive — works on phones, tablets and laptops

## 🧱 Tech stack

| Part | Tech |
| --- | --- |
| Frontend | React 19 + Vite (JavaScript) |
| Backend (user data) | Node.js + Express + Mongoose |
| Backend (data API) | Python + FastAPI + SQLAlchemy |
| Databases | MongoDB (favourites, trips) · PostgreSQL (traveller notes; SQLite file locally) |
| Country data | Runtime `.gz` datasets on the wanderhue-data project, fetched at startup (silent embedded fallback) |

```
wanderhue/
├── src/                  # React frontend (deployed to Vercel)
│   ├── api.js            # REST Countries calls + backend favourites calls
│   ├── storage.js        # localStorage fallback for favourites
│   ├── App.jsx           # Main app: search, filter, views, favourites
│   └── components/       # CountryCard, CountryDetail, FavouritesView...
├── backend/
│   ├── server.js         # Express server (health check + routes)
│   ├── models/Favourite.js   # Mongoose model for dream trips
│   └── routes/favourites.js  # GET / POST / PATCH / DELETE /api/favourites
└── README.md
```

## 🚀 Run the frontend (works on its own — no backend needed)

```bash
npm install
npm run dev        # open http://localhost:5173
npm run build      # production build (this is what Vercel runs)
```

The frontend fetches countries straight from the REST Countries API in the
browser, so it works fully even with no backend running. Dream trips are
saved in the browser's **localStorage** in that case (see below).

## 🗄️ Run the backend (needs MongoDB)

```bash
cd backend
npm install
cp .env.example .env    # then fill in your MONGODB_URI
npm start               # listens on http://localhost:5000
```

Check it is alive: open `http://localhost:5000/api/health` — it answers
`{ "status": "ok", "database": "connected" }` when MongoDB is up.

To make the **frontend use the backend** instead of localStorage, create a
`.env` file in the project root with:

```
VITE_API_URL=http://localhost:5000
```

…then restart `npm run dev`. (On Vercel, set `VITE_API_URL` as an environment
variable — but only once the backend itself is deployed somewhere.)

### API routes

| Method | Route | What it does |
| --- | --- | --- |
| `GET` | `/api/health` | Server + database status |
| `GET` | `/api/favourites` | List all dream trips (newest first) |
| `POST` | `/api/favourites` | Save a dream trip `{ cca3, name, flag, capital, region, note }` |
| `PATCH` | `/api/favourites/:cca3` | Change the note `{ note }` |
| `DELETE` | `/api/favourites/:cca3` | Remove a dream trip |

If MongoDB is not connected, `/api/favourites` answers **503** and the
frontend falls back to localStorage automatically.

## 🧩 Backends — honest status

There are **two** backends, and **both exist and work locally. Neither is
live yet.** The frontend works fully standalone on its runtime data in
`src/lib/runtime-data.js` (fetched from the wanderhue-data project, with a
silent embedded fallback in `src/data/`); the backends add syncing and server-side search once they
are deployed.

| Backend | What it does | Local status |
| --- | --- | --- |
| **MERN** — `backend/` (Node + Express + Mongoose) | User data: favourites (`/api/favourites`) and trip plans (`/api/trips`), plus `/api/health` reporting real DB status | ✅ Runs on `http://localhost:5000`; full CRUD smoke-tested against a real MongoDB. No Atlas account exists, so it runs **without a database** and answers 503 for data routes until one is set up. |
| **FastAPI + PostgreSQL** — `backend-fastapi/` (Python + SQLAlchemy) | Data API: countries, country detail, search (`/api/countries`, `/api/countries/{cca3}`, `/api/search`) and traveller notes (`/api/notes`) | ✅ Runs on `http://localhost:8000` on a local SQLite file; every endpoint smoke-tested with real data (250 countries). No Postgres account exists, so it runs on SQLite locally. |

The frontend talks to both through one module, `src/api-client.js`
(`fetchCountries`, `fetchCountry`, `searchCountries`, `getFavourites`,
`saveFavourite`, `removeFavourite`, `getTrips`, `saveTrip`, `getNotes`,
`saveNote`). It reads `VITE_FASTAPI_URL` and `VITE_MERN_URL` from the
environment and **falls back silently** to embedded data / localStorage
when a backend is not configured or not reachable — nothing ever throws
to the UI.

Going live needs the student's own free accounts plus backend hosting:
a **MongoDB Atlas** account (for the MERN backend), a **Neon or Supabase**
Postgres account (for the FastAPI backend), and a host for both services
(Render or Railway free tier). See `backend/README.md` and
`backend-fastapi/README.md` for the exact steps. Nobody should sign up
for these on the student's behalf.

## ☁️ Going live with MongoDB (free — what you still need to do)

No database account exists yet, so the deployed site currently stores dream
trips in the browser only. To make the backend + database live:

1. **Create a free MongoDB Atlas account** at <https://www.mongodb.com/cloud/atlas/register>
   (the free M0 tier is enough — no card needed).
2. **Create a free cluster** (M0), then in **Database Access** create a
   database user with a password.
3. In **Network Access**, add your IP — or `0.0.0.0/0` (allow from anywhere)
   if the backend will run on a server.
4. Click **Connect → Drivers**, copy the connection string. It looks like:
   `mongodb+srv://<username>:<password>@<cluster>.mongodb.net/wanderhue?retryWrites=true&w=majority`
5. Put that string as `MONGODB_URI` in `backend/.env` (locally), and in your
   hosting provider's environment variables when you deploy the backend.
6. Deploy the backend (e.g. Render, Railway or Fly.io — all have free tiers),
   then set `VITE_API_URL` to its public URL in the Vercel project settings
   and redeploy the frontend.

## 🌐 Deployment

The **frontend only** is deployed on Vercel (the backend is not deployed —
it runs locally with `npm start` as above). The live site is public with
SSO protection off.

## 📄 Licence

MIT — free to use, learn from and change.
