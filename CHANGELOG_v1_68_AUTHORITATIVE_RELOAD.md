# FELLAGUE WORLD v1.68 — Server-authoritative reload and ammunition

## Implemented
- Added a client reload-request RPC that transmits only the weapon identifier.
- The dedicated server validates player membership, alive state, weapon type, magazine capacity, reserve ammunition, and concurrent reload state.
- Reload duration is measured by the server; ammunition transfer and reserve reduction are committed only when the server timer completes.
- Server broadcasts reload-start and reload-complete events. The owning client plays the reload animation and applies server-confirmed magazine/reserve values.
- Server shot events now include the authoritative remaining magazine count so client HUD/inventory state can be corrected after firing.
- Pending reloads are cancelled when a peer disconnects or the session resets.

## Boundaries
- Weapon reserves currently use a server-side default reserve of three magazines when a weapon has no server inventory entry. Loot pickup/drop and full inventory replication are not yet implemented, so this is a protocol foundation, not a finished inventory economy.
- The existing simplified geometric hit test remains unchanged; server-side world collision and occlusion are still required.
- Godot runtime parsing and multi-device tests were not available in this environment. Static source checks only are reported.
