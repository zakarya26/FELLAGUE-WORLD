# v2.77 — Vehicle Operational Consequences

- Added `VehicleOperationModel`, a deterministic server-side policy layer derived from authoritative v2.76 component health.
- Engine damage now maps to bounded engine-power and maximum-speed factors.
- Individual wheel health maps to traction and front-axle steering factors.
- Fuel-tank condition maps to leak severity and low/high/critical fire-risk bands.
- Body or engine depletion produces an immobilized profile with zero propulsion factors.
- Profiles carry the source vehicle revision so server replication can reject stale derived state.
- Strictly validates health ranges, wheel identities, and consistency of the destroyed flag.
- This remains a backend gameplay contract. Godot vehicle physics, actual fire simulation, persistence wiring, and live multiplayer replication are not claimed as integrated.
