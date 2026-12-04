"""Conjecture's operational store (spec §31): PostgreSQL owns operational assurance records.

Its own database, role, models and migrations; never a host application's. Set
``CONJECTURE_DATABASE_URL`` (``postgresql+psycopg2://user:pass@host:5432/conjecture``).
Requires the ``platform`` extra (SQLAlchemy, Alembic, psycopg2).
"""
from .db import database_url, engine, session, upgrade  # noqa: F401
