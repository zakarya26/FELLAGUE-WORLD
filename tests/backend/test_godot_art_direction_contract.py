import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class GodotArtDirectionContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.art = (ROOT / "systems/ui/art_direction.gd").read_text()
        cls.lobby = (ROOT / "systems/ui/lobby.gd").read_text()
        cls.map_data = (ROOT / "systems/world/world_generation/map_data.gd").read_text()
        cls.zone = (ROOT / "systems/world/world_zones/zone.gd").read_text()
        cls.garage = (ROOT / "systems/ui/vehicle_garage_panel.gd").read_text()
        cls.touch = (ROOT / "systems/controls/mobile/touch_controls.gd").read_text()

    def test_shared_palette_and_style_helpers_exist(self):
        self.assertIn("const INK := Color(", self.art)
        self.assertIn("const POLAR_BLUE := Color(", self.art)
        self.assertIn("const GOLD := Color(", self.art)
        self.assertIn("static func panel_style(", self.art)
        self.assertIn("static func action_style(", self.art)

    def test_lobby_uses_shared_identity_and_mobile_layout(self):
        self.assertIn("const ART: Script = preload(", self.lobby)
        self.assertIn("ARCTIC TACTICAL • GLOBAL BATTLE ROYALE", self.lobby)
        self.assertIn("panel_width := clampf(screen.x * 0.34", self.lobby)
        self.assertIn("if screen.x < 800.0:", self.lobby)
        self.assertIn("ART.panel_style()", self.lobby)

    def test_all_regions_have_distinct_visual_profiles(self):
        self.assertIn("const ART_PROFILES := {", self.map_data)
        self.assertIn('static func region_art(zone_id: int) -> Dictionary:', self.map_data)
        self.assertIn("MapData.region_art(id)", self.zone)
        self.assertIn("MapData.region_art(id)", self.touch)

    def test_garage_reuses_shared_visual_language(self):
        self.assertIn("const ART: Script = preload(", self.garage)
        self.assertIn("ART.panel_style(", self.garage)
        self.assertIn("ART.field_style()", self.garage)


if __name__ == "__main__":
    unittest.main()
