# v2.69 — Advanced Multiplayer Synchronization

## Added
- Connected the existing monotonic, server-acknowledged local input reconciliation event to the Godot gameplay replication presentation bridge.
- Added a bounded visual correction offset (maximum 2 world units) so small authoritative corrections can be blended out instead of visibly snapping the local presentation.
- Added gradual correction decay and a safe hard-reset path for unusually large corrections.
- Rejected non-finite correction vectors before they can affect presentation.
- Added reconciliation counters and correction magnitude to replication diagnostics.
- Cleared transient correction state when a new match is allocated.

## Authority and gameplay safety
- The feature is presentation-only. It does not change server movement acceptance, hit validation, damage, inventory, match ownership, or authoritative simulation tick rate.
- Large corrections are not blended across the world; the visual offset is cleared so the scene can snap to the authoritative baseline through the normal player controller integration.
- The local player controller must apply `GameplayReplication.get_local_visual_correction_offset()` to its visual root (not its authoritative physics body) to display the smoothing effect.

## Integration note
- `local_reconciliation_visual_offset_changed(offset, acknowledged_input_sequence)` is available for player presentation code.
- No claim is made that the visual offset is applied automatically to a player scene; the scene/controller hookup and live Godot 4.8/Android testing remain integration tasks.
