#!/usr/bin/env python3
"""Static checks for the v1.73 online spectator camera and match entry flow."""
from pathlib import Path
import sys
root = Path(__file__).resolve().parents[1]
game = (root / "scripts/core/game.gd").read_text(encoding="utf-8")
lobby = (root / "systems/ui/lobby.gd").read_text(encoding="utf-8")
checks = {
    "spectator UI panel is created": 'name = "SpectatorPanel"' in game and '_create_spectator_hud(layer)' in game,
    "spectator previous and next controls exist": '_cycle_spectator_target(-1)' in game and '_cycle_spectator_target(1)' in game,
    "spectator requests go through server validation API": 'NetSession.request_spectator_target(_spectator_candidate_ids[_spectator_cursor])' in game,
    "spectator target signal is connected": 'NetSession.spectator_target_changed.connect(_on_spectator_target_changed)' in game,
    "spectator camera follows approved living remote actor": 'remote_players.get(_spectator_peer_id)' in game and 'spectator_actor.body.global_position' in game,
    "remote yaw and pitch are retained for camera orientation": 'remote.yaw = float(state["yaw"])' in game and 'remote.pitch = float(state["pitch"])' in game,
    "spectator target list refreshes on replicated state": '_refresh_spectator_candidates()' in game[game.index('func _on_remote_states_changed'):game.index('func _environment')],
    "elimination feed displays server events": 'NetSession.elimination_received.connect(_on_network_elimination_received)' in game and '_elimination_feed.text' in game,
    "dead online player sees spectator panel": 'not player.alive and not _over' in game,
    "online queue disables local training launch": '_play_button.disabled = true' in lobby and 'بانتظار تخصيص المباراة' in lobby,
    "match allocation automatically enters world scene": 'change_scene_to_file", "res://scenes/world/arantika.tscn"' in lobby,
}
for name, passed in checks.items():
    print(("PASS" if passed else "FAIL") + " | " + name)
failed = sum(not value for value in checks.values())
print(f"RESULT: {len(checks)-failed}/{len(checks)} passed")
sys.exit(1 if failed else 0)
