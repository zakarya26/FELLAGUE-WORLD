# CHANGELOG v1.5 — Polar terrain visual pass

## Implemented in the current project
- Added a deterministic secondary ridged-noise layer to mountain regions to break up smooth procedural peaks into finer alpine crags.
- Tightened the main ridge profile while keeping the existing zone height controls and POI flattening behaviour.
- Refined snow, exposed rock and blue-ice vertex colours to reduce the flat white look and improve material separation.
- Reduced snow material specular response and slightly increased roughness to avoid harsh glare.
- Rebalanced daylight exposure, ambient fill, saturation and sun energy while retaining the blue daytime sky.
- Kept the 2 km world bounds, all 25 zone IDs/layouts, chunk dimensions, streaming radii, collision and existing assets unchanged.

## Validation limits
- Static project validation and reorganisation proof are run for this pass.
- Godot 4.8 is not installed in this environment; engine import, scene execution, visual comparison and Android performance are not claimed as tested.
