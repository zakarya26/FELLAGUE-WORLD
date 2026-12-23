# TEST REPORT v1.32

- `tools/static_check.py`: 222 passed, 0 failed.
- `tools/verify_reorg.py`: 45 passed, 2 failed. The two failures (`body.glb`, `head.glb` differ from the
  original inventory) already exist in v1.31 (face-repair work) and are unrelated to this release.
- New pistol GLB: valid glTF 2.0, winding agrees with authored normals on 98.7-99.9% of triangles.
  Offline orthographic preview compared with the old model: correct orientation (muzzle +Z, grip down).

## Not tested (no Godot in this environment)
Godot 4.8 import/parse of the edited scripts, the zone-wall shader compile, bloom on the Compatibility renderer,
pistol alignment in the hand (`GRIP_PISTOL`), and Android frame rate. Open the project once in Godot 4.8 and
check the Output panel for errors; the pistol has ~9.8k triangles, so watch frame rate with many bots.
