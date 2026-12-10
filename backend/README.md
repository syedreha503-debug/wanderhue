# 🌍 WanderHue backend — Node + Express + MongoDB (MERN side)

This server stores **user data only**: dream trips (favourite countries)
and trip plans. Country data (names, places, dishes…) is **not** served
here — it comes from the embedded datasets in `src/data/` and the FastAPI
data API in `../backend-fastapi/`.

## Run it (locally)

```bash
cd backend
npm install
cp .env.example .env    # then fill in your MONGODB_URI
npm start               # listens on http://localhost:5000
```

Check it is alive: open `http://localhost:5000/api/health`.

## Without MongoDB

The server **still starts** with no `MONGODB_URI` set (or when MongoDB is
unreachable) — it never crashes over a missing database. In that state:

- `GET /api/health` answers 200 with `"database": "not connected"` and
  says so plainly.
- `/api/favourites` and `/api/trips` answer **503**, and the frontend
  falls back to browser localStorage automatically.

Nothing is faked: there is no in-memory database pretending to be MongoDB.

## Environment

| Variable | What it is |
| --- | --- |
| `MONGODB_URI` | MongoDB Atlas connection string (see below). Empty = no database. |
| `PORT` | Port to listen on (default `5000`). |

## API routes

| Method | Route | What it does |
| --- | --- | --- |
| `GET` | `/api/health` | Server + database status (`connected` / `not connected`) |
| `GET` | `/api/favourites` | List all dream trips (newest first) |
| `POST` | `/api/favourites` | Save a dream trip `{ cca3, name, flag, capital, region, note }` |
| `PATCH` | `/api/favourites/:cca3` | Change the note `{ note }` |
| `DELETE` | `/api/favourites/:cca3` | Remove a dream trip |
| `GET` | `/api/trips` | List all trip plans (newest first) |
| `POST` | `/api/trips` | Create a trip `{ title, countryCodes: ["FRA","ITA"], notes }` |
| `GET` | `/api/trips/:id` | One trip by its id |
| `PUT` | `/api/trips/:id` | Update a trip `{ title, countryCodes, notes }` |
| `DELETE` | `/api/trips/:id` | Remove a trip |

## Going live — a free MongoDB Atlas account is needed

No database account exists yet, so this backend is **not live**. To make it
live, the student needs to:

1. Create a free MongoDB Atlas account at
   <https://www.mongodb.com/cloud/atlas/register> (free M0 tier, no card).
2. Create a free cluster (M0), then in **Database Access** create a
   database user with a password.
3. In **Network Access**, add `0.0.0.0/0` (allow from anywhere) so a hosted
   backend can reach it.
4. Click **Connect → Drivers**, copy the connection string. It looks like:
   `mongodb+srv://<username>:<password>@<cluster>.mongodb.net/wanderhue?retryWrites=true&w=majority`
5. Put that string as `MONGODB_URI` in `backend/.env` (locally), and in the
   hosting provider's environment variables when the backend is deployed.
6. Deploy this backend (e.g. Render or Railway — both have free tiers),
   then set `VITE_MERN_URL` to its public URL in the Vercel project
   settings and redeploy the frontend.
