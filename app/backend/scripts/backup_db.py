"""Take a consistent SQLite backup and rotate old generations.

Called from entrypoint.sh before Alembic migrations run.

- Uses the SQLite online backup API (sqlite3.Connection.backup), so pages
  still sitting in the -wal file are included (plain `cp` misses them).
- Writes to a temporary file first and renames it only after
  `PRAGMA integrity_check` passes, so a half-written file is never kept.
- Keeps the newest BACKUP_KEEP files matching "<db name>.bak.<timestamp>"
  in BACKUP_DIR and deletes the rest.

Environment variables:
    DATABASE_URL  sqlite:///<path> (same convention as database.py)
    BACKUP_DIR    destination directory (default: ./backups)
    BACKUP_KEEP   number of generations to keep (default: 10, minimum 1)
"""
import os
import re
import sqlite3
import sys
from datetime import datetime

DEFAULT_DATABASE_URL = "sqlite:///./data/kakeibo.db"
SQLITE_PREFIX = "sqlite:///"


def _db_path() -> str | None:
    url = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
    if not url.startswith(SQLITE_PREFIX):
        return None
    return url[len(SQLITE_PREFIX):]


def _keep_count() -> int:
    raw = os.getenv("BACKUP_KEEP", "10")
    try:
        keep = int(raw)
    except ValueError:
        print(f"Invalid BACKUP_KEEP={raw!r}, falling back to 10")
        return 10
    # Always keep at least the backup we just made.
    return max(keep, 1)


def _backup(db_path: str, backup_dir: str) -> str:
    os.makedirs(backup_dir, exist_ok=True)
    base = os.path.basename(db_path)
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    dest = os.path.join(backup_dir, f"{base}.bak.{timestamp}")
    # Avoid clobbering a backup taken within the same second.
    suffix = 1
    while os.path.exists(dest):
        dest = os.path.join(backup_dir, f"{base}.bak.{timestamp}_{suffix}")
        suffix += 1
    tmp = dest + ".tmp"

    src = sqlite3.connect(db_path)
    dst = sqlite3.connect(tmp)
    try:
        src.backup(dst)
        result = dst.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        dst.close()
        src.close()

    if result != "ok":
        os.remove(tmp)
        raise RuntimeError(f"integrity_check failed on backup: {result}")
    os.replace(tmp, dest)
    return dest


def _rotate(db_path: str, backup_dir: str, keep: int) -> list[str]:
    base = os.path.basename(db_path)
    pattern = re.compile(rf"^{re.escape(base)}\.bak\.\d{{14}}(_\d+)?$")
    # Timestamp format sorts lexicographically in chronological order.
    backups = sorted(f for f in os.listdir(backup_dir) if pattern.match(f))
    removed = backups[:-keep]
    for name in removed:
        os.remove(os.path.join(backup_dir, name))
    return removed


def main() -> int:
    db_path = _db_path()
    if db_path is None:
        print("DATABASE_URL is not a local sqlite file, skipping backup")
        return 0
    if not os.path.isfile(db_path):
        print(f"No existing database file at {db_path}, skipping backup")
        return 0

    backup_dir = os.getenv("BACKUP_DIR", "./backups")
    keep = _keep_count()

    dest = _backup(db_path, backup_dir)
    print(f"Backed up database: {db_path} -> {dest}")

    removed = _rotate(db_path, backup_dir, keep)
    if removed:
        print(f"Removed {len(removed)} old backup(s), keeping newest {keep}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
