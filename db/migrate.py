"""
Apply versioned SQL migrations to the Supabase Postgres database.

Usage:
    python -m db.migrate

Environment:
    SUPABASE_DB_URL or DATABASE_URL must point to the Postgres connection string.
"""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path

from dotenv import load_dotenv
from psycopg import connect
from psycopg.rows import dict_row


MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def get_db_url() -> str:
    load_dotenv()
    db_url = os.getenv("SUPABASE_DB_URL") or os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError(
            "Missing SUPABASE_DB_URL (or DATABASE_URL). "
            "Set a Postgres connection string before running migrations."
        )
    return db_url


def ensure_migrations_table(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            create table if not exists public.schema_migrations (
              filename   text primary key,
              checksum   text not null,
              applied_at timestamptz not null default now()
            );
            """
        )


def list_migration_files() -> list[Path]:
    return sorted(MIGRATIONS_DIR.glob("*.sql"))


def file_checksum(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_applied_migrations(conn) -> dict[str, str]:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("select filename, checksum from public.schema_migrations order by filename;")
        rows = cur.fetchall()
    return {row["filename"]: row["checksum"] for row in rows}


def apply_migration(conn, path: Path, checksum: str) -> None:
    sql = path.read_text(encoding="utf-8")
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(sql)
            cur.execute(
                """
                insert into public.schema_migrations (filename, checksum)
                values (%s, %s);
                """,
                (path.name, checksum),
            )


def record_migration(conn, path: Path, checksum: str) -> None:
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                """
                insert into public.schema_migrations (filename, checksum)
                values (%s, %s)
                on conflict (filename) do nothing;
                """,
                (path.name, checksum),
            )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Apply or baseline database migrations.")
    parser.add_argument(
        "--baseline",
        action="store_true",
        help="Mark pending migrations as already applied without executing SQL.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    db_url = get_db_url()
    migration_files = list_migration_files()

    if not migration_files:
        print("No migration files found.")
        return

    with connect(db_url, autocommit=False) as conn:
        ensure_migrations_table(conn)
        conn.commit()

        applied = load_applied_migrations(conn)

        pending = []
        for path in migration_files:
            checksum = file_checksum(path)
            recorded = applied.get(path.name)
            if recorded:
                if recorded != checksum:
                    raise RuntimeError(
                        f"Migration checksum mismatch for {path.name}. "
                        "Do not edit applied migrations; create a new migration instead."
                    )
                print(f"SKIP  {path.name}")
                continue
            pending.append((path, checksum))

        if not pending:
            print("All migrations already applied.")
            return

        if args.baseline:
            for path, checksum in pending:
                print(f"BASELINE {path.name}")
                record_migration(conn, path, checksum)
                conn.commit()
            print("Baseline complete.")
            return

        for path, checksum in pending:
            print(f"APPLY {path.name}")
            apply_migration(conn, path, checksum)
            conn.commit()

    print("Migrations complete.")


if __name__ == "__main__":
    main()
