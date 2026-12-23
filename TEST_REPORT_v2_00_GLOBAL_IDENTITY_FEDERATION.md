# Test Report — v2.00 Global Identity Federation

Command: `python -m unittest discover -s tests/backend -v`

Result: **80 tests passed, 0 failed**.

New federation coverage (8 tests):
- registration and valid ticket resolution;
- duplicate regional account rejection;
- global case-insensitive username uniqueness;
- tampered ticket rejection;
- revocation invalidates existing tickets;
- reactivation permits new tickets;
- invalid account IDs and region identifiers rejected;
- weak signing secret rejected.

The existing authentication, fleet, automatic play, regional routing, and worldwide region contract tests also passed. Python compilation and ZIP integrity checks are recorded in the release validation performed for this archive.

Not tested: Godot 4.8 runtime, deployed HTTPS gateway, production secret manager, live regional servers, or end-to-end account linking across independently deployed regions.
