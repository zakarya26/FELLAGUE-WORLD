# v2.98 — Garage 3D Preview & Cosmetic Visualization

## Implemented
- Replaced the text-only preview placeholder with a live Godot `SubViewport` scene containing a camera, lighting, floor, and a procedural low-poly concept vehicle.
- Added a rotatable preview using mouse drag and Android touch drag, with slow idle rotation when the user is not interacting.
- Applied the authenticated inventory's selected paint, rim finish, and decal IDs to the preview materials.
- Updated the garage panel to refresh the preview when the selected owned vehicle or cosmetic selectors change.
- Clearly labelled the visualization as a concept placeholder; the repository does not yet contain an approved production drivable vehicle mesh, so no claim is made that this is the final in-game vehicle model.
- Kept ownership and cosmetic persistence on the existing authenticated account API path. The preview is visual-only and cannot modify vehicle gameplay attributes.

## Validation limits
- Added static contract tests for the 3D viewport, touch rotation, cosmetic material updates, and garage-panel binding.
- Godot 4.8 is not installed in this execution environment, so scene parsing, rendering, touch interaction, and Android performance remain to be validated in the editor/runtime.
- In-match cross-client cosmetic replication and global cross-region account persistence remain separate follow-up work.
