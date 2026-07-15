"""ChemResolve - Chunk 6: local SQLite cache.

PubChem lookups cost a network round-trip. Once we've resolved and verified a
molecule we store the result, so the next lookup of the same name is an instant
local hit instead of another API call. SQLite only - no heavier database (a
HARD RULE in the spec).
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone

# Default cache: ./cache under the working directory (not site-packages).
# Override with CHEMRESOLVE_CACHE if you want a fixed path.
def _default_db() -> str:
    env = os.environ.get("CHEMRESOLVE_CACHE")
    if env:
        return env
    return os.path.join(os.getcwd(), "cache", "molecules.sqlite")


_SCHEMA = """
CREATE TABLE IF NOT EXISTS molecules (
    query               TEXT PRIMARY KEY,
    smiles              TEXT,
    formula             TEXT,
    cid                 INTEGER,
    verification_status TEXT,
    timestamp           TEXT
)
"""


def _key(query: str) -> str:
    return query.strip().lower()


def _connect(db_path: str | None = None) -> sqlite3.Connection:
    path = db_path or _default_db()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute(_SCHEMA)
    return conn


def get(query: str, db_path: str | None = None) -> dict | None:
    """Return the cached record for `query`, or None on a miss."""
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM molecules WHERE query = ?", (_key(query),)
        ).fetchone()
    return dict(row) if row else None


def put(
    query: str,
    smiles: str,
    formula: str | None,
    cid: int | None,
    verification_status: str,
    db_path: str | None = None,
) -> None:
    """Insert or update the cached record for `query`."""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO molecules "
            "(query, smiles, formula, cid, verification_status, timestamp) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                _key(query),
                smiles,
                formula,
                cid,
                verification_status,
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
            ),
        )


def clear(db_path: str | None = None) -> None:
    """Empty the cache (used by tests)."""
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM molecules")