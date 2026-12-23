# FELLAGUE WORLD v1.75 — Tactical Server Bot AI

## Implemented
- Server-owned bot inventories and loadouts, separate from human peer data.
- Bots evaluate server-authored world loot based on health, rifle ammunition, weapon state, backpack state, and distance.
- Bots collect medkits, rifle ammunition, weapons when unarmed, and large backpacks using server-side range and inventory checks.
- Bots consume medkits through their server-owned inventory and update authoritative health.
- Picked-up rifle ammunition updates the server reserve used by bot reload logic.
- Added lightweight 8-direction terrain-aware steering with slope penalties for patrol, loot runs, and enemy approach.
- Added terrain-height ray sampling so bots do not fire through intervening terrain.
- Added local terrain-ridge cover selection when exposed to a nearby enemy, with a bounded cover decision interval.
- Squad members bias target selection toward enemies already engaged by nearby bots in the same team.
- Target changes clear stale cover goals; all movement, loot, healing, ammo, and damage remain server-authoritative.
- Bot inventory is included in the existing elimination drop flow.

## Validation
- v1.74 static bot audit: 15/15 passed.
- v1.75 tactical AI static audit: 12/12 passed.
- ZIP integrity check passed after packaging.

## Known limitations
- Cover and line-of-sight currently sample terrain height only. Building walls, doors, indoor navigation, and destructible cover are not yet queried by the headless server.
- Steering is local slope-aware steering, not full NavigationServer/A* pathfinding; it does not guarantee obstacle-free routes around buildings or cliffs.
- Bot loot decisions currently support medkits, rifle ammunition, weapon pickup when unarmed, and large backpacks; they do not yet use every item type or tactical key.
- The dedicated server does not yet have production load testing for 59 bots at 5 Hz.
- Godot 4.8 runtime, headless server, and multi-client/device tests were not run in this environment.
