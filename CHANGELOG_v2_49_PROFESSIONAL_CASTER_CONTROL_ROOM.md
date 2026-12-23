# v2.49 — Professional Caster Control Room

- Added persistent per-match primary/secondary caster assignments.
- Added producer/admin-gated commentary and highlight enable controls.
- Added an append-only operator audit log and a latest-50 audit view.
- Added strict input validation and explicit trusted-gateway identity boundary.
- Documented suggested internal gateway routes and clarified that the control flags must be enforced by the trusted publisher before HMAC signing.
- No Godot client receives broadcast signing secrets; this release adds no client-side privileged write path.

Validation is recorded in `TEST_REPORT_v2_49_PROFESSIONAL_CASTER_CONTROL_ROOM.md`.
