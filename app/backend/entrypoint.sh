#!/bin/sh
# Container entrypoint: back up the SQLite file (if any), apply pending
# Alembic migrations, then hand off to uvicorn.
set -eu

# Back up the SQLite file with the online backup API (WAL-safe) and keep
# only the newest BACKUP_KEEP generations in BACKUP_DIR.
# See scripts/backup_db.py for details.
python scripts/backup_db.py

echo "Applying database migrations..."
alembic upgrade head

echo "Starting application server..."
exec uvicorn main:app --host 0.0.0.0 --port 8000
