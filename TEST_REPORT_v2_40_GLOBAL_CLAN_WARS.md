# Test Report — v2.40 Global Clan Wars

Automated unit coverage includes leader permissions, invalid/self challenges, duplicate active challenges, acceptance state, trusted HMAC result validation, duplicate match replay rejection, win/draw scoring, cancellation, and completion guards.

Runtime validation is limited to the local Python/SQLite test environment. Godot 4.8 client integration, production HTTP route wiring, cross-region match-server federation, and live network load testing remain deployment/integration tasks.
