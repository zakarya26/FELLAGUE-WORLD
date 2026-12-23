# Global Identity Federation — v2.00

`GlobalIdentityDirectory` provides the identity-routing registry required by a worldwide game account model.

## Data model
- `global_subject`: stable global UUID for the player.
- `regional_account_id`: existing account UUID at the player's home region; unique across the directory.
- `username_key`: globally unique, case-insensitive username key.
- `home_region`: data-driven region identifier; no fixed region list.
- `active`: central revocation switch.

## Python interface

```python
from pathlib import Path
from backend.auth.global_identity import GlobalIdentityDirectory

directory = GlobalIdentityDirectory(
    Path("data/global_identity.sqlite3"),
    signing_secret=bytes.fromhex("<64+ hex chars from a secret manager>"),
)

# Only after the regional account has been authenticated and ownership proven:
status, identity = directory.register_identity(regional_account_id, username, home_region)
status, ticket = directory.issue_ticket(identity["global_subject"])
status, player_route = directory.resolve_ticket(ticket["federation_ticket"])
```

Use a random secret of at least 32 bytes, shared only with trusted gateway components. Never put it in the game client or commit a real value to source control. Run behind HTTPS. Tickets are audience-bound to `fellague-world-gateway` and expire after 300 seconds. Resolution rechecks the live directory, so deactivation revokes already-issued tickets.

## Required next integration
1. Authenticate credentials at the player's existing home-region auth service.
2. Prove account ownership before linking the regional UUID to a global subject.
3. Issue a short-lived federation ticket from the central identity service.
4. Let the global play gateway resolve the ticket and use `home_region` as the account data authority.
5. Run matchmaking against measured latency and live capacity; the player still presses one Play button only.
6. Preserve the home-region authority for progression/results unless a deliberate, audited account migration is performed.

This module does not yet expose a public HTTP service or automatically merge legacy regional accounts. It is a tested library component and must not be represented as a live worldwide login deployment.
