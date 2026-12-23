from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
auth = (ROOT / "backend/auth/auth_server.py").read_text()
backup = (ROOT / "backend/ops/backup_sqlite.py").read_text()
tests = (ROOT / "tests/backend/test_auth_server.py").read_text()
checks = {
    "private match result endpoint": '"/internal/v1/match-result"' in auth,
    "internal key constant-time compare": "hmac.compare_digest(supplied_key, self.internal_api_key)" in auth,
    "region ownership validation": "account_id, self.region" in auth,
    "idempotent match ledger": "PRIMARY KEY(match_id, account_id)" in auth,
    "server-calculated XP": "def xp_for_result" in auth,
    "no client-provided XP accepted": 'item.get("xp"' not in auth,
    "SQLite online backup": "src.backup(dst)" in backup,
    "backup integrity check": 'PRAGMA integrity_check' in backup,
    "backup restrictive permissions": "0o600" in backup,
    "regression tests present": "test_match_result_is_idempotent" in tests and "test_internal_match_result_route_requires_service_key" in tests,
}
for label, passed in checks.items():
    print(("PASS" if passed else "FAIL") + " - " + label)
if not all(checks.values()):
    raise SystemExit(1)
print(f"{len(checks)}/{len(checks)} checks passed")
