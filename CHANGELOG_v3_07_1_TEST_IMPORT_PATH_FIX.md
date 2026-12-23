# v3.07.1 — Legacy Backend Test Import Path Fix

- Added a repository-level `pytest.ini` with `pythonpath = .` so `backend.*` imports resolve consistently when pytest is launched from the project root or another working directory.
- Kept the existing backend package layout and production code unchanged; this is a test-discovery/import-path correction, not a runtime backend behavior change.
- Removed packaged Python and pytest caches so stale bytecode paths from earlier extracted builds cannot contaminate validation.
