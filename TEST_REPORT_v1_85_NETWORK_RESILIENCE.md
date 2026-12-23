# Test Report — v1.85 NETWORK RESILIENCE

## Automated checks
- Backend unit suite: 35/35 passed.
- Python bytecode compilation: passed.
- JSON configuration parse: passed.
- ZIP integrity: passed.

## Not executed / not proven
- Godot 4.8 parser, import, and runtime validation were not executed because the Godot 4.8 executable is not installed in this environment.
- ENet probe RTT/jitter/loss was not measured between physical devices or public regional servers.
- End-to-end mobile reconnect during live combat was not exercised.
- A server-process crash cannot restore combat state; v1.85's 45-second state restoration applies only while the original dedicated-server process remains alive.
- Production MENA/Europe gateway, DNS, TLS, firewall, and Android/PC network behavior remain unverified.

## Manual validation required
1. Launch one MENA and one Europe dedicated server with their regional secrets.
2. Connect two real clients to the same region and confirm the lobby quality line updates.
3. Disconnect one client for less than 45 seconds during combat; reconnect with the same account and verify position, health, inventory, and loadout.
4. Leave a client disconnected beyond 45 seconds and verify it is eliminated once.
5. Drop the server process and confirm the limitation: reservation endpoint may recover, but prior combat state does not.
