# FELLAGUE WORLD v1.70 — Region loot spawn and network pickup visuals

## Implemented
- The dedicated server now seeds six deterministic loot pickups in each of the 25 map regions when a match is allocated (150 map pickups total).
- Spawn coordinates are generated from the shared `MapData` region centers and the same deterministic `TerrainHeight` function used by the client. The headless server does not load 3D world scenes.
- Loot seeding is batched in memory and sent as one initial reliable snapshot instead of broadcasting a growing snapshot for every item.
- Clients cache the latest authoritative loot snapshot, including snapshots received before the world scene finishes loading.
- The world scene creates pickup visuals using the project's existing weapon, backpack, medkit, ammo-box, and heatpack GLB assets.
- Players can interact with these visuals; the client submits only the server-issued pickup ID. The server remains responsible for range, alive-state, item, stack, and inventory-slot validation.
- Visuals disappear or update when the server's next loot snapshot confirms a pickup or partial stack change.
- Client-side pickup requests are rate-limited to prevent rapid repeated button submissions.
- Corrected the legacy static-check expectation for the already-existing zero-based squad IDs so the full project audit reflects the actual deployment code.

## Scope and limitations
- The 150 map pickups are deterministic and distributed across all 25 regions, but their offsets are broad POI-area placements, not yet authored to individual building interiors, shelves, crates, or room layouts.
- The authoritative server inventory is updated on pickup, but the existing local weapon/equipment HUD and equip/use actions are not yet fully driven by the server inventory snapshot.
- Bot loot decisions and bot inventory remain local AI systems; this update wires authoritative loot for connected human clients only.
- Static checks pass. Godot 4.8 parsing/runtime, headless server execution, Android rendering, and multi-device pickup contention tests were not run in this environment.
