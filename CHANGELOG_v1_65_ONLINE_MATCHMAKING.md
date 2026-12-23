# v1.65 — Online matchmaking foundation

- Added an ENet networking autoload that can run as a dedicated server or connect as a client.
- Added a 60-peer dedicated-server capacity and a server-controlled 25-second queue window.
- Server counts connected human peers and computes the remaining bot slots at match allocation.
- Added peer disconnect handling and lobby connection/status UI with editable server IP/DNS.
- Added deployment notes for a Linux headless server and UDP firewall configuration.
- Preserved the existing local training launch path.

## Not yet complete
This is the first networking milestone, not a finished online game. Replicated player actors, authoritative movement/combat, hit validation, anti-cheat, reconnects, accounts, matchmaking regions, and real multi-device gameplay tests remain outstanding. No public server has been deployed.
