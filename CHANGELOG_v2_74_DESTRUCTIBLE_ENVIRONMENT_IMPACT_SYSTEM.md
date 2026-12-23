# FELLAGUE WORLD v2.74 — Destructible Environment & Impact System

## Added
- Added a server-authoritative environment damage service for registered props.
- Added material profiles for glass, wood, ice, metal, concrete, and reinforced concrete.
- Added bounded impact damage, penetration-resistance scaling, durability, destruction state, and revision counters.
- Added idempotent impact-event handling and optimistic revision checks to prevent duplicate or stale mutations.
- Added validated snapshots and restoration of environment durability and processed-event IDs.
- Added Godot surface tint presets for impact presentation. These presets do not decide collision, penetration, or damage.

## Safety and authority
- Unconfirmed client impacts cannot mutate environment state.
- Player health, weapon ammo, and weapon firing cadence are outside this service.
- Reinforced concrete is configured as non-destructible; this avoids accidentally opening critical map geometry.
- Production integration still needs server collision/material lookup, persistence wiring, replicated destruction events, and client-side debris/mesh replacement.

## Validation
- Python contract/unit tests cover authority, material differentiation, idempotency, revision conflicts, destruction thresholds, immutable structures, input validation, and snapshot recovery.
- Godot 4.8 parsing/runtime and Android profiling are not claimed unless executed separately.
