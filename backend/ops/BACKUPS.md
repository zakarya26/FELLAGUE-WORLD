# Regional account database backups

Run one backup job per regional SQLite database on its host. The script uses SQLite's online backup API (safe with WAL mode), verifies the backup with `PRAGMA integrity_check`, writes the completed file atomically, restricts permissions to owner read/write, and retains the newest 14 backups by default.

```sh
python3 backend/ops/backup_sqlite.py \
  --database data/accounts_mena.sqlite3 \
  --destination /var/backups/fellague/mena --keep 14
```

Use `accounts_europe.sqlite3` and a separate destination for Europe. Schedule through systemd timer or cron. Copy encrypted backups off-host to independent storage; this script itself does not encrypt, upload, or test restoration. Perform periodic restore drills before production.
