#!/usr/bin/env bash
# Runs every Godot-based check. Needs Godot 4.8 on PATH (or GODOT=/path/to/godot).
# Usage, from the project root: bash tests/run_godot_validation.sh
set -u
GODOT="${GODOT:-godot}"
cd "$(dirname "$0")/.."
LOG=$(mktemp "godot-validation.XXXXXX.log")
fail=0

run_logged() {
  local label="$1"
  shift
  local tmp
  tmp=$(mktemp)
  echo "== $label"
  "$@" >"$tmp" 2>&1
  local status=$?
  cat "$tmp" | tee -a "$LOG"
  if [ "$status" -ne 0 ]; then
    echo "FAILED (exit $status): $label"
    fail=1
  fi
  rm -f "$tmp"
}

echo "== Godot version"
if ! command -v "$GODOT" >/dev/null 2>&1; then
  echo "Godot executable not found: $GODOT"
  echo "Set GODOT=/path/to/Godot_v4.8-stable or add it to PATH."
  exit 2
fi
VERSION=$("$GODOT" --version 2>&1)
version_status=$?
echo "$VERSION" | tee -a "$LOG"
if [ "$version_status" -ne 0 ] || ! echo "$VERSION" | grep -Eq '^4\.8([. -]|$)'; then
  echo "Expected Godot 4.8; refusing to validate with another version."
  exit 2
fi

run_logged "Import resources" "$GODOT" --headless --path . --import

echo "== Parse every script"
while IFS= read -r -d '' f; do
  run_logged "Parse $f" "$GODOT" --headless --path . --check-only --script "res://$f"
done < <(find systems scripts tests -name '*.gd' -print0)

for t in tests/integration/smoke_test.gd tests/terrain/terrain_test.gd tests/animation/animation_test.gd tests/controls/controls_test.gd; do
  tmp=$(mktemp)
  echo "== $t"
  "$GODOT" --headless --path . -s "res://$t" >"$tmp" 2>&1
  status=$?
  cat "$tmp" | tee -a "$LOG"
  if [ "$status" -ne 0 ] || grep -Eq '(^|[[:space:]])FAIL([:[:space:]]|$)|FAILED|SCRIPT ERROR|Parse Error|ERROR:|Failed to load' "$tmp"; then
    echo "FAILED: $t"
    fail=1
  fi
  rm -f "$tmp"
done

echo "== Engine errors in the log"
if grep -E 'SCRIPT ERROR|Parse Error|ERROR:|Failed to load' "$LOG" | sort -u | head -40; then
  fail=1
fi
if [ "$fail" -eq 0 ]; then
  echo "GODOT VALIDATION: PASSED"
else
  echo "GODOT VALIDATION: FAILED (log: $LOG)"
fi
exit "$fail"
