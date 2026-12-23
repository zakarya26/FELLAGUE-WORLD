# FELLAGUE WORLD — Inspection & Discovery v0.1

## Scope
A standalone Godot 4.8 module inspired by the functional concepts of Inspection System Pro. It is a clean implementation, not a port of Unreal Engine Blueprints or protected marketplace source.

## Files
- `systems/inspection/inspection_entry.gd`: data resource for documents, 3D previews, audio and cinematic metadata.
- `systems/inspection/inspection_registry.gd`: registration, discovery state and local ConfigFile persistence.
- `systems/inspection/inspection_interactable.gd`: distance-gated interaction adapter for world objects.
- `systems/inspection/inspection_viewer.gd`: isolated document/model/audio viewer shell.
- `systems/inspection/discovery_menu.gd`: scrollable discovered-items journal with type labels.
- `systems/inspection/inspection_module.gd`: host-scene adapter that initializes entries, loads saved discoveries, and routes interactions.

## Integration boundary
No changes are made to the player controller, character scene, world manager, main HUD, input map, or existing assets. The host scene must explicitly provide the registry and viewer to an interactable. This avoids introducing an autoload or changing project-wide startup behavior in this first increment.

## Known limitations
- Cinematic playback is a placeholder adapter; no cutscene player is wired.
- 3D preview supports pointer/touch orbit and zoom controls, but model auto-framing and per-model pivot offsets are not implemented yet.
- Persistence stores discovered IDs only and saves when a new discovery is recorded. The module adapter registers entries before loading saved IDs.
- Android touch interaction is supported in the preview viewport; responsive panel layout and in-world prompt integration still require device testing.

## Validation status
Archive integrity and source-level structural checks are performed separately. Godot runtime validation is required before this module can be declared engine-tested. No runtime result is claimed without Godot 4.8 execution.
