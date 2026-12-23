# Test Report — v3.08.3 Precision Hitbox Calibration & Skeletal Validation

| Validation | Result |
|---|---:|
| Focused combat/weapon/animation/hitbox contract tests | 30 passed |
| GLB skeletal calibration audit | Passed: GLB v2, 183 joints, hash matched, 13 calibration bones |
| GDScript static check | 426 passed, 0 failed |
| Full backend suite | Not confirmed; bounded invocation exceeded the available execution window |
| Godot 4.8 parser/runtime | Not run; executable unavailable |
| Live multi-client hitbox calibration | Not run |
| Python/pytest cache artifacts in package | Removed |

Static contract tests verify code structure and data flow. They do not prove runtime hit accuracy. The new capsules are bind-pose calibrated and must be validated against actual animations and network latency in Godot before production tuning.
