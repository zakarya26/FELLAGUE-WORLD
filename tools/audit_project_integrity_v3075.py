#!/usr/bin/env python3
"""Read-only structural audit for FELLAGUE WORLD (Godot 4.8 + Python backend)."""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE_SUFFIXES = {".gd", ".py"}
IGNORED_RES_PREFIXES = ("res://.godot/",)


def main() -> int:
    failures: list[str] = []
    checks = 0

    project_file = ROOT / "project.godot"
    if not project_file.is_file():
        print("FAIL: project.godot missing")
        return 1

    project_text = project_file.read_text(encoding="utf-8")
    autoloads = re.findall(r'^\w+="\*res://([^\"]+)"', project_text, re.M)
    for target in autoloads:
        checks += 1
        if not (ROOT / target).is_file():
            failures.append(f"autoload target missing: {target}")

    resource_files = [project_file, *ROOT.rglob("*.tscn"), *ROOT.rglob("*.tres"),
                      *ROOT.rglob("*.gd")]
    for source in resource_files:
        try:
            content = source.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        for target in re.findall(r'res://([^\"\s)]+)', content):
            if target.startswith(IGNORED_RES_PREFIXES):
                continue
            checks += 1
            if not (ROOT / target).exists():
                failures.append(f"resource target missing: {source.relative_to(ROOT)} -> {target}")

    for suffix in CODE_SUFFIXES:
        names = Counter(path.name for path in ROOT.rglob(f"*{suffix}") if path.is_file())
        for name, count in names.items():
            if count > 1:
                failures.append(f"duplicate {suffix} basename ({count}): {name}")
                checks += 1

    forbidden_dirs = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".godot"}
    for path in ROOT.rglob("*"):
        if path.is_dir() and path.name in forbidden_dirs:
            failures.append(f"generated cache directory present: {path.relative_to(ROOT)}")
            checks += 1
        elif path.is_file() and (path.suffix in {".pyc", ".pyo", ".tmp", ".swp", ".swo"}):
            failures.append(f"generated temporary file present: {path.relative_to(ROOT)}")
            checks += 1

    print(f"Project integrity audit: {checks} checks, {len(failures)} failures")
    for failure in failures:
        print(f"FAIL: {failure}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
