#!/usr/bin/env python3
"""Consistent SQLite online backup with restrictive permissions and retention."""
from __future__ import annotations
import argparse
import os
import sqlite3
import time
from pathlib import Path


def backup(source: Path, destination_dir: Path, keep: int = 14) -> Path:
    if isinstance(keep, bool) or not isinstance(keep, int) or keep < 1:
        raise ValueError("keep must be a positive integer")
    if not source.is_file():
        raise SystemExit(f"Database does not exist: {source}")
    destination_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime()) + f"{time.time_ns() % 1_000_000_000:09d}Z"
    target = destination_dir / f"{source.stem}_{stamp}.sqlite3"
    temporary = target.with_suffix(target.suffix + ".tmp")
    with sqlite3.connect(source) as src, sqlite3.connect(temporary) as dst:
        src.backup(dst)
        result = dst.execute("PRAGMA integrity_check").fetchone()
        if not result or result[0] != "ok":
            raise SystemExit(f"Backup integrity check failed: {result}")
    os.chmod(temporary, 0o600)
    temporary.replace(target)
    # Backup timestamps use nanosecond-suffix UTC names. Sort by name rather than
    # mtime: rapid backups can share the same filesystem timestamp resolution,
    # and mtime sorting would silently retain a stale oldest copy.
    backups = sorted(destination_dir.glob(f"{source.stem}_*.sqlite3"), key=lambda p: p.name, reverse=True)
    for old in backups[keep:]:
        old.unlink(missing_ok=True)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    parser.add_argument("--keep", type=int, default=14)
    args = parser.parse_args()
    if args.keep < 1:
        parser.error("--keep must be at least 1")
    print(backup(args.database, args.destination, args.keep))


if __name__ == "__main__":
    main()
