# Database Migrations

Use versioned `.sql` files in this directory to evolve the schema.

Rules:
- Never edit a migration after it has been applied to a shared database.
- Add a new file like `0002_add_some_column.sql` for every schema change.
- Keep data backfills separate from destructive cleanups when possible.

Commands:
- Apply migrations: `python -m db.migrate`
- Baseline an already-created database: `python -m db.migrate --baseline`
- Check schema: `python -m db.check_schema`

Environment:
- Set `SUPABASE_DB_URL` in `.env` to your Postgres connection string.
