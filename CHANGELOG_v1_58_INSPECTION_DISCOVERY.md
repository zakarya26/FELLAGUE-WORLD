# FELLAGUE WORLD v1.58 — Inspection & Discovery increment

Base: `FELLAGUE_WORLD_v1_57(1)-1.zip`.
Engine target: Godot 4.8 Stable.

## Added
- Standalone InspectionEntry resource for document, 3D model, audio, and cinematic metadata.
- InspectionRegistry with ID registration, discovery state, and local ConfigFile persistence.
- InspectionInteractable distance-gated interaction adapter.
- InspectionViewer for document/audio presentation and isolated 3D preview.
- Mouse/touch orbit, wheel/pinch-independent button zoom, and reset controls for the 3D preview.
- Scrollable Discovery journal with entry type labels.
- InspectionModule host adapter to register entries, load discoveries, and route interaction calls.
- Design notes and a headless registry test script.

## Preservation
- Existing project files were extracted from the supplied v1.57 ZIP into a fresh directory.
- No existing project files were edited or deleted in this increment.
- The main scene, player controller, character, input map, and existing assets remain unchanged.

## Validation
- ZIP integrity: checked.
- Static module structure and feature-presence checks: passed.
- Godot 4.8 parser/import/runtime test: not run; Godot executable is unavailable in this environment.
- Android device interaction test: not run.

This increment is a source-level implementation, not a claim of engine/runtime certification.
