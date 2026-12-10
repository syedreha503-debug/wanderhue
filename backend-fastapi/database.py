"""Database setup for the WanderHue FastAPI data API.

DATABASE_URL decides the database:
  - postgresql://...  -> PostgreSQL (Neon / Supabase in production).
  - unset / empty    -> a local SQLite file ./wanderhue.db (dev default),
                        so the API runs with no account at all.

Only the traveller-notes table lives here; country data comes from the
JSON datasets in ../src/data/ (loaded in main.py), not from the database.
"""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()

if DATABASE_URL:
    # PostgreSQL (Neon / Supabase). psycopg2 is the driver.
    SQLALCHEMY_DATABASE_URL = DATABASE_URL
    _IS_POSTGRES = True
else:
    # Local dev fallback: a plain SQLite file next to this code.
    SQLALCHEMY_DATABASE_URL = "sqlite:///./wanderhue.db"
    _IS_POSTGRES = False

connect_args = {} if _IS_POSTGRES else {"check_same_thread": False}

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def is_postgres() -> bool:
    return _IS_POSTGRES
