# FELLAGUE WORLD v1.71 — Authoritative inventory, equipment and use integration

## Implemented
- Added server-owned loadout state for the selected weapon, backpack tier, slot capacity, and health snapshot.
- Added validated equip requests. The client sends an item ID only; the server checks ownership, alive state, and supported equipment type before changing the loadout.
- Normalized the region loot ID `rifle` to the combat system's existing `ak` weapon ID so pickup, equip, firing, and reload use one canonical weapon identity.
- The first weapon picked up is automatically selected when the player has no selected weapon.
- Added validated server-side use actions for medkits and heat injectors; the server consumes the owned item and applies bounded healing.
- Backpack upgrades change the server-side inventory slot limit; dropping an equipped weapon/backpack resets the corresponding loadout state.
- Server-authoritative reload now consumes ammunition from the player's server inventory instead of granting a free reserve pool. Shooting and reloading require the weapon to be equipped.
- Added client-side inventory/loadout snapshot caches so state received before the world scene loads is not lost.
- Connected the world game and player actor to inventory/loadout signals. The local player's weapon visuals, backpack, medkit count, weapon selection, and online heal action now follow server snapshots.

## Validation
- New authoritative inventory/equipment audit: 20 checks.
- Existing authoritative loot audit: 14/14.
- Region loot integration audit: 12/12.
- Existing project static audit: 325 passed, 0 failed.
- Godot 4.8 parser/runtime, live dedicated-server session, and two-device tests were not run in this environment.

## Remaining integration work
- Server-authoritative death handling and dropping the complete inventory on death.
- Replicate equipped weapon/backpack visuals for remote human characters (the current loadout signal is available; remote actor presentation still needs wiring).
- Integrate every local/offline loot and bot inventory path with the network match rules so online clients cannot accidentally consume local-only pickups.
- Run a real host + two clients test before calling online gameplay validated.
