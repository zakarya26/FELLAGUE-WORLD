# v2.97 — Authenticated Vehicle Inventory & Account Persistence

## Implemented
- Added regional account-database tables for vehicle ownership and cosmetic profiles.
- Added `GET /v1/vehicles`, which derives account identity from the bearer token and returns at most 128 vehicles owned by that account.
- Added `GET /v1/vehicles/{vehicle_id}/cosmetics` and `POST /v1/vehicles/cosmetics` with server-side ownership checks and strict cosmetic allowlists.
- Added `POST /internal/v1/vehicle-grant`, protected by `X-Fellague-Internal-Key`, for trusted game/economy services to grant a vehicle. Repeated identical grants are idempotent; conflicting ownership is rejected.
- Added the Godot `VehicleGarageAPI` HTTP client and connected the lobby to load real inventory and save cosmetics.
- Restored saved paint, rim finish, and decal selections in the garage controls from account API inventory responses.
- Preserved the in-match `VehicleGarageRuntime` authority path; account API persistence is separate and cannot modify vehicle performance or combat attributes.

## API contract
- `GET /v1/vehicles` — authenticated bearer token; returns `{region, vehicles:[{vehicle_id, vehicle_type, acquired_at, paint_id, rim_finish_id, decal_id, customization_revision}]}`.
- `GET /v1/vehicles/{vehicle_id}/cosmetics` — authenticated owner only.
- `POST /v1/vehicles/cosmetics` — authenticated owner only; body contains `vehicle_id`, `paint_id`, `rim_finish_id`, `decal_id`.
- `POST /internal/v1/vehicle-grant` — internal service key only; body contains `account_id`, `vehicle_id`, `vehicle_type`, optional `source`.

## Deployment notes and limits
- Each regional auth service persists vehicles in its own configured SQLite account database. This enables account persistence across devices connecting to that same regional account service; it is not yet a globally replicated cross-region vehicle database. Cross-region federation/replication remains a separate deployment task.
- Vehicle grants must be issued by trusted progression, purchase, or entitlement services; never expose the internal grant key to game clients.
- Production deployments must use HTTPS and durable database backups/replication appropriate to the region.
- The repository currently contains no drivable vehicle mesh asset suitable for a faithful garage 3D preview; the panel therefore continues to avoid displaying a fabricated vehicle preview. A real preview requires approved vehicle assets/scenes.
- Godot 4.8 editor/runtime, ENet multi-client visual integration, live regional HTTPS deployment, and physical Android validation remain outstanding.
