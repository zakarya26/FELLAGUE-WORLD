#!/usr/bin/env python3
"""Regression audit for v1.76 server bot AI reliability fixes."""
from pathlib import Path
import re
import sys
root = Path(__file__).resolve().parents[1]
net = (root / "systems/network/network_session.gd").read_text(encoding="utf-8")
checks = {
    "active cover expiry reads from the active bot record": 'now < float(active_cover_record.get("cover_until", 0.0))' in net,
    "stale undefined bot_record cover reference is absent from bot processing": 'now < float(bot_record.get("cover_until", 0.0))' not in net,
    "target selection still owns and persists bot_record locally": 'var bot_record: Dictionary = _server_bots[bot_id]' in net and '_server_bots[bot_id] = bot_record' in net,
    "cover goals are cleared when the selected enemy changes": 'bot_record.erase("cover_goal")' in net and 'bot_record["cover_until"] = 0.0' in net,
    "bot AI remains server-authoritative": 'if not is_server or not match_started:' in net,
    "bot movement still samples authoritative terrain height": 'TerrainHeight.height(candidate.x, candidate.z)' in net,
    "bot fire still checks terrain occlusion": 'not _bot_terrain_blocks_shot(position' in net,
    "elimination still routes through shared authoritative handler": '_finalize_player_elimination(target_id, bot_id, "rifle")' in net,
}
for label, passed in checks.items():
    print(("PASS" if passed else "FAIL") + " | " + label)
failed = sum(not value for value in checks.values())
sys.exit(1 if failed else 0)
