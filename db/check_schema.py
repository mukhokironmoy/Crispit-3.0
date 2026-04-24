"""
Check whether the expected Crispit tables and migrations are present.

Usage:
    python -m db.check_schema
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from psycopg import connect


EXPECTED_TABLES = [
    "users",
    "user_api_keys",
    "note_modes",
    "prompt_templates",
    "youtube_channels",
    "tracked_channels",
    "custom_prompts",
    "videos",
    "transcripts",
    "summary_jobs",
    "summary_outputs",
    "delivery_jobs",
    "schema_migrations",
]


def get_db_url() -> str:
    load_dotenv()
    db_url = os.getenv("SUPABASE_DB_URL") or os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError(
            "Missing SUPABASE_DB_URL (or DATABASE_URL). "
            "Set a Postgres connection string before checking schema."
        )
    return db_url


def main() -> None:
    with connect(get_db_url()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                select table_name
                from information_schema.tables
                where table_schema = 'public'
                order by table_name;
                """
            )
            found_tables = {row[0] for row in cur.fetchall()}

            if "schema_migrations" in found_tables:
                cur.execute(
                    """
                    select filename, applied_at
                    from public.schema_migrations
                    order by filename;
                    """
                )
                applied = cur.fetchall()
            else:
                applied = []

    missing = [table for table in EXPECTED_TABLES if table not in found_tables]

    print("Schema check")
    print("=" * 50)

    if missing:
        print("Missing tables:")
        for table in missing:
            print(f"  - {table}")
    else:
        print("All expected public tables are present.")

    print()
    print("Applied migrations:")
    if applied:
        for filename, applied_at in applied:
            print(f"  - {filename} ({applied_at})")
    else:
        print("  - none")

    print()
    if missing:
        print("Schema check failed.")
        raise SystemExit(1)

    print("Schema check passed.")


if __name__ == "__main__":
    main()
