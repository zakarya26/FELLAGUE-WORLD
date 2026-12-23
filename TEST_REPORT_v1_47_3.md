# Test report v1.47.3

## Static checks
- [x] Aircraft speed constant is 130 m/s.
- [x] Full route terrain sampling interval is 25 m.
- [x] Aircraft cruise clearance is highest sampled terrain + 300 m.
- [x] Aircraft terrain-streaming look-ahead is 2,200 m.
- [x] Original project structure and assets retained during archive extraction/repackaging.

## Not yet verified
- Godot editor/import and runtime launch were not available in this pass.
- Android device performance, aircraft visual clearance on every procedural route, and visible LOD transitions still require an in-game test.

## Next step
- Run the project in Godot and inspect a full aircraft crossing over mountain ridges, then test continuous ground movement across multiple streamed chunks/regions. Adjust only the specific issue observed.
