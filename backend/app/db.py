"""Base SQLite : création du fichier et du schéma, connexions courtes.

Une connexion par appel (sqlite3 est inclus dans Python, rien à installer).
"""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS analyses (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT    NOT NULL,          -- ISO 8601, UTC
    crop       TEXT    NOT NULL,
    minutes    INTEGER NOT NULL,
    nb_points  INTEGER NOT NULL,
    summary    TEXT    NOT NULL DEFAULT '',
    alerts     TEXT    NOT NULL,          -- JSON (liste)
    stats      TEXT    NOT NULL           -- JSON (dict complet)
);
CREATE INDEX IF NOT EXISTS idx_analyses_created ON analyses (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_analyses_crop    ON analyses (crop);
"""


def init_db() -> None:
    Path(settings.db_path).parent.mkdir(parents=True, exist_ok=True)
    with get_conn() as conn:
        conn.executescript(SCHEMA)


@contextmanager
def get_conn():
    conn = sqlite3.connect(settings.db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()