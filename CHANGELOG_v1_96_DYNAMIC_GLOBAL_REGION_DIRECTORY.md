# v1.96 — Dynamic Global Region Directory

- Removed the client-side hard-coded two-region fallback.
- Added configured default-region selection with first-enabled fallback.
- Added duplicate/empty region-ID filtering.
- Added safe lobby behavior when no playable region is configured.
- Documented that sample geographic entries are examples, not a fixed catalog or limit.
- Confirmed fleet preflight supports 25 independently configured test regions in an automated contract test.
- Preserved region isolation and manual region selection.
