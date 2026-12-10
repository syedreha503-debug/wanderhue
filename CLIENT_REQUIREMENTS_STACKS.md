# Client requirement — stacks (added 2026-12-09, during rebuild)

**The rebuild must use FastAPI + MERN stack + PostgreSQL — all of them** (her original message, 2026-12-07: "Use fastapi mern stack postgre if possible").

- Frontend: React + Vite (as now).
- MERN side: Express/Node backend + MongoDB (the backend/ code already exists — make it real and wired in: Dream Trips / favourites saved through the API, not just localStorage, when the backend is up).
- FastAPI + PostgreSQL side: a FastAPI service (Python) with PostgreSQL models — give it a real job in the site (e.g. the places/dishes/data API, search, or reviews), not a decorative folder.
- For the preview the frontend may use embedded/runtime data directly, but both backends must exist in the project with real endpoints and a README explaining how to run them and what is needed to go live (MongoDB Atlas + Neon/Supabase Postgres accounts, backend hosting). Do NOT pretend a backend is live when it isn't — name exactly what needs her accounts.
