import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "mitra.db"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def get_connection(path=DB_PATH):
    """Open the database, creating or upgrading tables. The caller closes it."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    columns = [row["name"] for row in conn.execute("PRAGMA table_info(sessions)")]
    if "pinned" not in columns:
        with conn:
            conn.execute(
                "ALTER TABLE sessions ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0"
            )
    if "model" not in columns:
        with conn:
            conn.execute(
                "ALTER TABLE sessions ADD COLUMN model TEXT NOT NULL "
                "DEFAULT 'openai/gpt-oss-20b'"
            )
    columns = [row["name"] for row in conn.execute("PRAGMA table_info(messages)")]
    if "reply_to" not in columns:
        with conn:
            conn.execute("ALTER TABLE messages ADD COLUMN reply_to INTEGER")
    return conn
