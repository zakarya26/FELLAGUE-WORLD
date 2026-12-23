# FELLAGUE WORLD v2.00 — Global Identity Federation Foundation

## Added
- Added `backend/auth/global_identity.py`, a central identity directory that maps a stable global subject to one regional account and its home region.
- Added short-lived, signed federation tickets for trusted gateway hand-off (`5` minute lifetime).
- Added identity activation/revocation; revocation invalidates previously issued tickets at resolution time.
- Enforced global username uniqueness and one-to-one regional-account mapping.
- Kept passwords and password hashes out of the global directory; regional authentication remains responsible for credential verification.

## Safety and deployment boundaries
- This is a federation foundation, not a deployed global identity provider.
- A production rollout still requires HTTPS, secret management/rotation, gateway authentication, regional-auth integration, database backups, and migration/linking of existing accounts.
- Do not create a second global identity for an existing regional account. Account linking must require proof of control of the regional account before registration in the directory.
- No regional databases are merged, no active match is moved, and no player is silently transferred between regions.
