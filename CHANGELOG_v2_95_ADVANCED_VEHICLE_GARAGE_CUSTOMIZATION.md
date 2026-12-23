# v2.95 — Advanced Vehicle Garage & Customization

## Added
- Added `VehicleGarageRuntime` as a Godot autoload for server-authoritative vehicle cosmetics.
- Added authenticated peer-to-account registration and trusted vehicle ownership assignment hooks.
- Added whitelisted body paint, rim finish, and decal selections.
- Added visual bindings for vehicle body meshes, up to eight wheel meshes, and up to eight optional decal nodes.
- Added material duplication before tinting so shared imported materials are not mutated across unrelated vehicles.
- Added reliable, revisioned cosmetic replication and stale-request rejection.
- Added a `customization_changed` signal for account/profile persistence integration.

## Security and gameplay constraints
- Customization is cosmetic only; it does not alter speed, handling, damage, armor, hitboxes, or collision.
- Clients submit cosmetic IDs only. The server derives account identity from the authenticated peer binding and checks vehicle ownership.
- Server-side account/peer binding and vehicle ownership must be populated by the authentication and garage inventory services.
- The account/profile persistence service must subscribe to `customization_changed`; this runtime does not claim durable persistence by itself.

## Scene integration
- Register body, wheel, and optional decal visual nodes on server and clients using `register_vehicle_visuals`.
- On the server, bind authenticated peers using `register_authenticated_peer` and assign ownership using `set_vehicle_owner`.
- Connect the garage UI to `request_customization` using allowed IDs and a monotonically increasing request sequence.
- Connect `customization_changed` to the account/profile persistence layer.
