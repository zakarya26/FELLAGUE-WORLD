#!/usr/bin/env python3
"""Validate the shipped character rig against the server hitbox calibration manifest."""
import hashlib, json, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
manifest_path = ROOT / "systems/combat/hitbox/character_rig_calibration.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
asset = ROOT / manifest["rig_asset"]
raw = asset.read_bytes()
assert hashlib.sha256(raw).hexdigest() == manifest["rig_sha256"], "body.glb changed; recalibrate hit volumes"
magic, version, total = struct.unpack_from("<III", raw, 0)
assert magic == 0x46546C67 and version == 2 and total == len(raw), "invalid GLB header"
offset = 12
jdoc = None
while offset < total:
    length, chunk_type = struct.unpack_from("<II", raw, offset)
    offset += 8
    chunk = raw[offset:offset + length]
    offset += length
    if chunk_type == 0x4E4F534A:
        jdoc = json.loads(chunk.decode("utf-8"))
        break
assert jdoc is not None, "GLB JSON chunk missing"
skins = jdoc.get("skins", [])
assert len(skins) == 1, f"expected one character skin, got {len(skins)}"
joints = skins[0].get("joints", [])
nodes = jdoc.get("nodes", [])
names = {nodes[i].get("name", "") for i in joints}
assert len(joints) == manifest["skin_joint_count"], "skin joint count changed; recalibrate"
missing = sorted(set(manifest["measured_joint_origins"]) - names)
assert not missing, f"calibration bones missing: {missing}"
print(f"PASS: GLB v{version}, {len(joints)} joints, SHA-256 matched, {len(manifest['measured_joint_origins'])} calibration bones present")
