import json
import struct
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CLIPS = {
    "Jump_Up",
    "Rifle_Run_To_Stop",
    "Standing_Death_Forward",
    "Pistol_Kneeling_Idle",
    "Unarmed_Run_Forward",
    "Brutal_Assassination",
}


def read_glb(path: Path) -> dict:
    data = path.read_bytes()
    if data[:4] != b"glTF" or struct.unpack_from("<I", data, 4)[0] != 2:
        raise AssertionError(f"{path} is not a glTF 2.0 binary")
    chunk_size, chunk_type = struct.unpack_from("<II", data, 12)
    if chunk_type != 0x4E4F534A:
        raise AssertionError(f"{path} has no leading JSON chunk")
    return json.loads(data[20 : 20 + chunk_size])


class CharacterAnimationRetargetAssetTests(unittest.TestCase):
    def test_original_rig_is_preserved_and_active_asset_adds_six_clips(self):
        original = read_glb(ROOT / "assets/characters/player/body.glb")
        active = read_glb(ROOT / "assets/characters/player/body.retargeted.glb")
        original_names = {animation["name"] for animation in original["animations"]}
        active_names = {animation["name"] for animation in active["animations"]}

        self.assertEqual(len(original_names), 57)
        self.assertTrue(original_names <= active_names)
        self.assertTrue(CLIPS <= active_names)
        self.assertEqual(len(active["skins"][0]["joints"]), 183)
        self.assertEqual(len(active["meshes"]), 15)

    def test_each_retargeted_clip_tracks_the_original_anatomical_rig(self):
        active = read_glb(ROOT / "assets/characters/player/body.retargeted.glb")
        clips = {animation["name"]: animation for animation in active["animations"]}
        node_names = [node.get("name", "") for node in active["nodes"]]

        for clip_name in CLIPS:
            with self.subTest(clip=clip_name):
                animation = clips[clip_name]
                targets = {
                    node_names[channel["target"]["node"]]
                    for channel in animation["channels"]
                }
                self.assertTrue({"Sacrum", "r_humerus", "r_femur"} <= targets)
                self.assertTrue({"r_proximal phalange1", "l_proximal phalange5"} <= targets)
                self.assertLessEqual(len(targets), 60)

    def test_manifest_records_source_and_mapping_for_every_clip(self):
        manifest = json.loads(
            (ROOT / "systems/character/animation/mixamo_retarget_manifest.json").read_text()
        )
        self.assertEqual(manifest["target_joint_count"], 183)
        self.assertEqual(set(manifest["clips"]), CLIPS)
        for clip in manifest["clips"].values():
            self.assertTrue((ROOT / "assets/animation_sources" / clip["source"]).is_file())
            self.assertIn("rest matrices", clip["method"])
            self.assertIn("horizontal travel removed", clip["root_motion"])
            self.assertIn("mixamorig:Hips", clip["bone_map"])


if __name__ == "__main__":
    unittest.main()
