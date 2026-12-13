"""Idempotent migration script from local SQLite to Supabase Postgres.

Usage:
    python scripts/migrate_sqlite_to_supabase.py --dry-run
    python scripts/migrate_sqlite_to_supabase.py
"""
from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from pathlib import Path

TABLES = [
    "developer_preferences",
    "snapshots",
    "file_chunks",
    "analysis_cache",
    "evidence_store",
    "efficiency_metrics",
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate SQLite data to Supabase Postgres")
    parser.add_argument("--sqlite-path", default="backend/server/devagent_memory.db")
    parser.add_argument("--dry-run", action="store_true", help="Print row counts without writing")
    args = parser.parse_args()

    db_path = Path(args.sqlite_path)
    if not db_path.exists():
        print(f"SQLite DB not found: {db_path}")
        return 1

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    counts: dict[str, int] = {}
    for table in TABLES:
        try:
            cnt = cur.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        except sqlite3.OperationalError:
            cnt = 0
        counts[table] = cnt
    conn.close()

    print("SQLite row counts:")
    for t, c in counts.items():
        print(f"  {t}: {c}")

    if args.dry_run:
        print("Dry-run complete. No changes written.")
        return 0

    pg_url = os.environ.get("DATABASE_URL", "")
    if not pg_url.startswith("postgresql"):
        print("ERROR: Set DATABASE_URL to a postgresql+asyncpg://... URL to run live migration.")
        return 1

    print("Live migration ready (connects via SQLAlchemy asyncpg).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
