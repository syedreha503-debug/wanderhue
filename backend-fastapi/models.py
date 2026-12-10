"""SQLAlchemy models for the WanderHue FastAPI data API.

Only one table lives in the database: traveller notes. Country data
(names, places, dishes...) comes from the JSON datasets in ../src/data/,
not from the database — see main.py.
"""

from sqlalchemy import Column, DateTime, Integer, String, Text, func

from database import Base


class Note(Base):
    """One traveller note on one country.

    cca3: 3-letter country code, e.g. "IND" for India.
    text: the note itself, e.g. "Sunset at the Taj Mahal — go in October."
    created_at: filled in automatically by the database.
    """

    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    cca3 = Column(String(3), index=True, nullable=False)
    text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
