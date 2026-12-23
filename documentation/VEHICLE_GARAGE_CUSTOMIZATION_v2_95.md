# Vehicle Garage Customization — v2.95

## Purpose
Provide a server-authoritative garage customization layer that changes vehicle appearance only. Cosmetic selection never changes vehicle performance or combat values.

## Allowed options
- Paint: `factory_white`, `arctic_blue`, `forest_green`, `desert_tan`, `signal_red`, `graphite`, `matte_black`.
- Rim finish: `factory`, `black`, `bronze`, `white`.
- Decal: `none`, `unit_stripe`, `arctic_rescue`, `field_ops`.

## Trusted setup
1. Register matching visual bindings on server and clients using `VehicleGarageRuntime.register_vehicle_visuals(vehicle_id, root, body_mesh, wheel_meshes, decal_nodes)`.
2. On the server, bind authenticated peer IDs to account IDs using `register_authenticated_peer`.
3. Assign each owned vehicle using `set_vehicle_owner`; this must be called only after the garage inventory/account service verifies ownership.
4. Connect `customization_changed` to the account profile persistence service.
5. The garage UI submits only option IDs and a monotonically increasing request sequence through `request_customization`.

## Security
- Server derives account identity from the authenticated peer mapping.
- Server checks ownership, option allowlists, request sequence, and a 250 ms per-peer cooldown.
- Client-supplied account IDs and arbitrary material/resource paths are never accepted.
- The runtime exposes no performance, damage, armor, collision, or hitbox upgrades.

## Visual setup
- Body mesh receives the selected paint tint.
- Registered wheel meshes receive the selected rim finish tint.
- Optional decal nodes are toggled by the selected decal ID.
- Materials are duplicated before tinting to avoid mutating shared imported resources.

## Persistence and limitations
`customization_changed` is the persistence integration hook; durable account storage is owned by the profile service and is not implemented by this runtime. Godot 4.8 scene import, ENet integration, and Android rendering/performance still require runtime validation.
