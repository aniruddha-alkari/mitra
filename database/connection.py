import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "mitra.db"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def get_connection(path=DB_PATH):
    """Open the database, creating missing tables. The caller closes it."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    return conn
