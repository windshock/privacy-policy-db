import sqlite3
from pathlib import Path

from .util import MIGRATIONS


def migrations():
    return sorted(MIGRATIONS.glob("[0-9][0-9][0-9][0-9]_*.sql"))


def connect(path) -> sqlite3.Connection:
    path = Path(path)
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def migrate(conn: sqlite3.Connection) -> int:
    current = conn.execute("PRAGMA user_version").fetchone()[0]
    for file in migrations():
        version = int(file.name[:4])
        if version <= current:
            continue
        with conn:
            conn.executescript(file.read_text(encoding="utf-8"))
            conn.execute(f"PRAGMA user_version = {version}")
        current = version
    return current
