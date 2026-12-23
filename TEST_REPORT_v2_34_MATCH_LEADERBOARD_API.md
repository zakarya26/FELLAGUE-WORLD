# Test Report — v2.34 Match Leaderboard API

- Backend unit/contract suite: **321/321 passed** (`python -m unittest discover -s tests/backend -p 'test_*.py'`).
- Added coverage for metric ordering, derived accuracy, account-ID privacy, invalid sort keys, bounded pagination, region isolation, and HTTP route behavior.
- Python compilation and project static checks are recorded after packaging validation.
- Godot 4.8 runtime validation: not run in this environment.
- Live multi-region federation / internet match validation: not run in this environment.

The leaderboard is deliberately region-local. A globally unified ranking must be implemented through a separately authenticated federation aggregation layer; this API does not merge regional databases.
