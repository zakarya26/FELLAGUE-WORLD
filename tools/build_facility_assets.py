#!/usr/bin/env python3
"""Build detailed, reusable Antarctic facility GLBs for FELLAGUE WORLD.
The assets use layered architectural forms and PBR materials, not placeholder cubes.
Run from the project root: python3 tools/build_facility_assets.py
"""
from pathlib import Path
import math
import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "environment" / "facilities"
OUT.mkdir(parents=True, exist_ok=True)

PALETTE = {
    "steel": ([82, 101, 119, 255], 0.55, 0.62),
    "light_steel": ([151, 166, 179, 255], 0.42, 0.68),
    "dark_steel": ([37, 51, 65, 255], 0.62, 0.72),
    "snow": ([221, 235, 246, 255], 0.0, 0.92),
    "ice": ([91, 157, 193, 255], 0.18, 0.34),
    "glass": ([32, 83, 112, 255], 0.48, 0.22),
    "warning": ([205, 119, 45, 255], 0.18, 0.62),
    "concrete": ([104, 112, 119, 255], 0.0, 0.93),
    "rubber": ([31, 38, 45, 255], 0.0, 0.94),
    "white": ([240, 245, 249, 255], 0.0, 0.9),
}
MATERIALS = {
    name: PBRMaterial(name=name, baseColorFactor=rgba, metallicFactor=metal, roughnessFactor=rough)
    for name, (rgba, metal, rough) in PALETTE.items()
}


def scene_builder():
    scene = trimesh.Scene()
    serial = 0

    def add(name, mesh, material):
        nonlocal serial
        if mesh is None or len(mesh.vertices) == 0:
            return
        mesh.remove_unreferenced_vertices()
        mesh.visual = TextureVisuals(material=MATERIALS[material])
        serial += 1
        scene.add_geometry(mesh, node_name=f"{name}_{serial:03d}", geom_name=f"{name}_{serial:03d}")

    def box(name, extents, pos, material, bevel_scale=None):
        mesh = trimesh.creation.box(extents=np.asarray(extents, dtype=float))
        mesh.apply_translation(pos)
        add(name, mesh, material)

    def cylinder(name, radius, height, pos, material, sections=20, axis=None):
        mesh = trimesh.creation.cylinder(radius=radius, height=height, sections=sections)
        target_axis = np.asarray(axis if axis is not None else (0, 1, 0), dtype=float)
        matrix = trimesh.geometry.align_vectors([0, 0, 1], target_axis)
        if matrix is not None:
            mesh.apply_transform(matrix)
        mesh.apply_translation(pos)
        add(name, mesh, material)

    def sphere(name, scale, pos, material, subdivisions=2):
        mesh = trimesh.creation.icosphere(subdivisions=subdivisions, radius=1.0)
        mesh.apply_scale(np.asarray(scale, dtype=float))
        mesh.apply_translation(pos)
        add(name, mesh, material)

    def beam(name, a, b, radius, material, sections=10):
        a = np.asarray(a, dtype=float); b = np.asarray(b, dtype=float)
        direction = b - a
        length = float(np.linalg.norm(direction))
        if length < 1e-5:
            return
        mesh = trimesh.creation.cylinder(radius=radius, height=length, sections=sections)
        matrix = trimesh.geometry.align_vectors([0, 0, 1], direction / length)
        if matrix is not None:
            mesh.apply_transform(matrix)
        mesh.apply_translation((a + b) * 0.5)
        add(name, mesh, material)

    def arch_surface(name, width, wall_top, rise, length, material, segments=24, z_offset=0.0, start=0.0, end=math.pi):
        vertices = []
        for z in (-length * 0.5 + z_offset, length * 0.5 + z_offset):
            for i in range(segments + 1):
                theta = start + (end - start) * i / segments
                vertices.append([math.cos(theta) * width * 0.5, wall_top + math.sin(theta) * rise, z])
        faces = []
        row = segments + 1
        for i in range(segments):
            a, b = i, i + 1
            c, d = row + i + 1, row + i
            faces.extend([[a, b, c], [a, c, d]])
        mesh = trimesh.Trimesh(vertices=np.asarray(vertices), faces=np.asarray(faces), process=True)
        mesh.fix_normals()
        add(name, mesh, material)

    return scene, box, cylinder, sphere, beam, arch_surface


def export_scene(scene, path):
    # Merge same-material parts so the imported facility has a compact draw-call
    # footprint and only a handful of static collision meshes.
    groups = {}
    for geometry in scene.geometry.values():
        material = getattr(geometry.visual, "material", None)
        material_name = getattr(material, "name", "steel")
        groups.setdefault(material_name, []).append(geometry)
    compact = trimesh.Scene()
    for material_name, meshes in groups.items():
        merged = trimesh.util.concatenate(meshes)
        merged.visual = TextureVisuals(material=MATERIALS.get(material_name, MATERIALS["steel"]))
        compact.add_geometry(merged, node_name=f"facility_{material_name}", geom_name=f"facility_{material_name}")
    Path(path).write_bytes(trimesh.exchange.gltf.export_glb(compact))


def build_hangar():
    scene, box, cylinder, sphere, beam, arch = scene_builder()
    # Arched insulated hangar, 34 m wide x 46 m long.
    box("foundation_slab", (34, 0.8, 46), (0, 0.4, 0), "concrete")
    box("left_insulated_wall", (1.0, 7.2, 44), (-16.2, 3.6, 0), "steel")
    box("right_insulated_wall", (1.0, 7.2, 44), (16.2, 3.6, 0), "steel")
    box("rear_wall", (32, 7.0, 1.0), (0, 3.5, 22), "light_steel")
    # Front wall leaves a large service aperture and a segmented sliding door.
    box("front_left_pier", (8.5, 7.0, 0.9), (-11.75, 3.5, -22), "light_steel")
    box("front_right_pier", (8.5, 7.0, 0.9), (11.75, 3.5, -22), "light_steel")
    box("front_header", (15.5, 1.1, 1.1), (0, 6.65, -22), "dark_steel")
    for x in np.linspace(-7.0, 7.0, 15):
        box("hangar_door_rib", (0.16, 5.7, 0.18), (x, 3.0, -21.45), "light_steel")
    box("hangar_door_lower_rail", (14.2, 0.22, 0.25), (0, 0.35, -21.35), "dark_steel")
    box("hangar_door_upper_rail", (14.2, 0.22, 0.25), (0, 5.75, -21.35), "dark_steel")
    # Curved roof and structural ribs.
    arch("arched_roof_shell", 32, 7.0, 6.0, 44, "dark_steel", segments=32)
    arch("snow_cap_roof", 30.8, 7.05, 6.0, 43.5, "snow", segments=20, start=0.52, end=2.62)
    for z in (-18, -9, 0, 9, 18):
        for i in range(17):
            theta = math.pi * i / 16
            x = math.cos(theta) * 16.1
            y = 7.0 + math.sin(theta) * 6.05
            beam("roof_rib", (x, y, z), (x * 0.985, y - 0.18, z), 0.12, "light_steel", 8)
    # Side glazing, exterior service conduits and ventilation.
    for side in (-1, 1):
        for z in (-14, -7, 0, 7, 14):
            box("side_window_glass", (0.08, 1.9, 3.0), (side * 16.75, 4.2, z), "glass")
            box("window_sill", (0.35, 0.16, 3.25), (side * 16.72, 3.15, z), "light_steel")
        for z in (-18, -6, 6, 18):
            cylinder("wall_vent", 0.32, 1.1, (side * 16.85, 6.2, z), "dark_steel", 12, axis=(1, 0, 0))
        beam("service_pipe", (side * 17.0, 1.1, -18), (side * 17.0, 1.1, 18), 0.09, "warning")
    # Rooftop plant, exhausts, floodlights and snow drift forms.
    for x, z in [(-7, 10), (7, 10), (-7, -8), (7, -8)]:
        cylinder("exhaust_stack", 0.48, 2.2, (x, 13.0, z), "light_steel", 16)
        cylinder("exhaust_lip", 0.62, 0.18, (x, 14.1, z), "dark_steel", 16)
    for x in (-14, 14):
        box("floodlight_housing", (0.7, 0.45, 0.9), (x, 7.5, -21.0), "warning")
    for x, z in [(-15, -17), (15, -17), (-15, 17), (15, 17)]:
        sphere("snow_drift", (2.6, 0.6, 3.2), (x, 0.2, z), "snow", 2)
    # Entry vestibule on the right flank.
    box("airlock_base", (5.0, 0.5, 5.0), (19.0, 0.25, 7.0), "concrete")
    box("airlock_body", (4.4, 3.2, 4.4), (19.0, 1.9, 7.0), "steel")
    box("airlock_roof", (5.0, 0.35, 5.0), (19.0, 3.7, 7.0), "snow")
    box("airlock_glass", (0.08, 2.0, 1.3), (21.23, 2.0, 7.0), "glass")
    export_scene(scene, OUT / "research_hangar.glb")


def build_barracks():
    scene, box, cylinder, sphere, beam, arch = scene_builder()
    # Raised insulated polar barracks with a pitched roof and articulated facade.
    box("foundation", (25, 0.8, 15), (0, 0.4, 0), "concrete")
    for x in (-10.8, -5.4, 0, 5.4, 10.8):
        cylinder("foundation_pile", 0.35, 1.2, (x, -0.45, -6.2), "dark_steel", 12)
        cylinder("foundation_pile", 0.35, 1.2, (x, -0.45, 6.2), "dark_steel", 12)
    box("main_wall_mass", (23, 7.2, 13), (0, 3.9, 0), "steel")
    # Recessed facade bands and insulated panel rhythm.
    for x in np.linspace(-10.0, 10.0, 9):
        box("facade_joint", (0.12, 6.4, 0.08), (x, 4.0, -6.58), "dark_steel")
    box("lower_facade_band", (23.2, 0.35, 0.22), (0, 1.0, -6.62), "light_steel")
    box("upper_facade_band", (23.2, 0.28, 0.22), (0, 6.3, -6.62), "light_steel")
    # Gable roof: two pitched metal planes with a thick snow ridge.
    for side in (-1, 1):
        roof = trimesh.creation.box(extents=(14.8, 0.38, 15.8))
        angle = math.radians(24) * side
        rot = trimesh.transformations.rotation_matrix(angle, [0, 0, 1])
        roof.apply_transform(rot)
        roof.apply_translation((side * 3.55, 8.0, 0))
        roof.visual = TextureVisuals(material=MATERIALS["dark_steel"])
        scene.add_geometry(roof, node_name=f"roof_panel_{side}", geom_name=f"roof_panel_{side}")
        snow = trimesh.creation.box(extents=(13.8, 0.18, 15.2))
        snow.apply_transform(rot)
        snow.apply_translation((side * 3.55, 8.23, 0))
        snow.visual = TextureVisuals(material=MATERIALS["snow"])
        scene.add_geometry(snow, node_name=f"snow_roof_{side}", geom_name=f"snow_roof_{side}")
    cylinder("ridge_vent", 0.28, 14.5, (0, 9.0, 0), "light_steel", 16, axis=(0, 0, 1))
    # Glazed windows with deep frames and security shutters.
    for x in (-8.5, -4.0, 4.0, 8.5):
        box("window_glass", (2.3, 1.7, 0.12), (x, 4.3, -6.72), "glass")
        for dx in (-1.25, 1.25):
            box("window_frame", (0.12, 2.0, 0.18), (x + dx, 4.3, -6.78), "light_steel")
        box("window_header", (2.7, 0.12, 0.18), (x, 5.25, -6.78), "light_steel")
    # Entrance vestibule and steps.
    box("entry_canopy", (4.8, 0.28, 2.6), (0, 7.2, -8.0), "light_steel")
    box("entry_door", (1.6, 3.1, 0.18), (0, 2.3, -6.72), "dark_steel")
    for i in range(4):
        box("entry_step", (3.0, 0.22, 0.65), (0, 0.45 - i * 0.08, -7.1 - i * 0.65), "concrete")
    # Side ventilation, heater units, cable conduits and roof antennas.
    for z in (-4.5, 0, 4.5):
        box("side_vent", (0.15, 1.0, 1.6), (11.65, 4.0, z), "dark_steel")
        box("heater_unit", (1.2, 1.0, 1.8), (12.4, 1.3, z), "light_steel")
    cylinder("radio_mast", 0.09, 3.0, (-8.5, 10.0, 3.0), "dark_steel", 10)
    beam("mast_brace", (-8.5, 8.8, 3.0), (-10.5, 7.0, 3.0), 0.06, "warning")
    sphere("snow_bank", (3.0, 0.55, 1.2), (-10.0, 0.18, 6.0), "snow")
    sphere("snow_bank", (2.6, 0.5, 1.0), (10.0, 0.15, -6.0), "snow")
    export_scene(scene, OUT / "polar_barracks.glb")


def build_radar_station():
    scene, box, cylinder, sphere, beam, arch = scene_builder()
    # Octagonal elevated radar platform and tapered steel tower.
    cylinder("concrete_footing", 7.5, 0.9, (0, 0.45, 0), "concrete", 12)
    cylinder("tower_shaft", 4.4, 8.0, (0, 4.4, 0), "steel", 12)
    cylinder("upper_platform", 6.2, 0.55, (0, 8.6, 0), "dark_steel", 12)
    cylinder("platform_rim", 6.35, 0.22, (0, 8.95, 0), "light_steel", 16)
    # Radial support legs and cross-bracing.
    for i in range(8):
        angle = 2 * math.pi * i / 8
        x, z = math.cos(angle), math.sin(angle)
        beam("tower_support", (x * 6.4, 0.6, z * 6.4), (x * 4.0, 8.2, z * 4.0), 0.22, "light_steel", 12)
        beam("tower_cross_brace", (x * 6.0, 2.4, z * 6.0), (x * 4.8, 6.0, z * 4.8), 0.09, "dark_steel", 8)
    # Rotating radar assembly with a concave dish and central feed arm.
    cylinder("radar_rotator", 1.0, 1.0, (0, 9.6, 0), "warning", 16)
    cylinder("radar_pedestal", 0.28, 3.6, (0, 11.6, 0), "light_steel", 12)
    beam("dish_support_left", (-4.0, 12.0, 0), (0, 13.4, 0), 0.16, "dark_steel")
    beam("dish_support_right", (4.0, 12.0, 0), (0, 13.4, 0), 0.16, "dark_steel")
    # Parabolic reflector surface, tilted toward the horizon.
    verts = []
    faces = []
    rings, segments = 8, 32
    for r_i in range(rings + 1):
        r = r_i / rings
        for j in range(segments + 1):
            theta = 2 * math.pi * j / segments
            x = 4.2 * r * math.cos(theta)
            z = 0.35 * r * math.sin(theta)
            y = 13.2 + 1.05 * r * r
            verts.append([x, y, z])
    for r_i in range(rings):
        for j in range(segments):
            a = r_i * (segments + 1) + j
            b = a + 1
            c = a + (segments + 1) + 1
            d = a + (segments + 1)
            faces.extend([[a, b, c], [a, c, d]])
    dish = trimesh.Trimesh(vertices=np.asarray(verts), faces=np.asarray(faces), process=True)
    dish.fix_normals()
    dish.visual = TextureVisuals(material=MATERIALS["light_steel"])
    scene.add_geometry(dish, node_name="radar_dish", geom_name="radar_dish")
    sphere("radome", (1.5, 0.75, 1.5), (0, 14.8, 0), "ice", 3)
    cylinder("lightning_rod", 0.06, 2.0, (0, 16.5, 0), "warning", 8)
    for i in range(8):
        angle = 2 * math.pi * i / 8
        x, z = math.cos(angle), math.sin(angle)
        cylinder("platform_beacon", 0.13, 0.38, (x * 5.7, 9.25, z * 5.7), "warning", 8)
    # Enclosed service module at the foot of the tower.
    box("service_module", (5.8, 3.1, 5.2), (0, 2.1, -8.2), "steel")
    box("service_module_roof", (6.2, 0.35, 5.6), (0, 3.85, -8.2), "snow")
    box("service_glass", (1.8, 1.5, 0.12), (0, 2.1, -10.86), "glass")
    export_scene(scene, OUT / "polar_radar_station.glb")


def build_fuel_depot():
    scene, box, cylinder, sphere, beam, arch = scene_builder()
    # Two horizontal insulated cryogenic tanks on cradles, with piping and containment.
    box("containment_slab", (24, 0.7, 15), (0, 0.35, 0), "concrete")
    for z in (-4.2, 4.2):
        cylinder("tank_shell", 3.0, 14.0, (0, 3.8, z), "light_steel", 32, axis=(1, 0, 0))
        cylinder("tank_end_cap_left", 2.95, 0.45, (-7.15, 3.8, z), "dark_steel", 32, axis=(1, 0, 0))
        cylinder("tank_end_cap_right", 2.95, 0.45, (7.15, 3.8, z), "dark_steel", 32, axis=(1, 0, 0))
        for x in (-4.8, 4.8):
            beam("tank_saddle_leg", (x, 0.6, z - 2.1), (x, 3.2, z - 1.3), 0.22, "dark_steel")
            beam("tank_saddle_leg", (x, 0.6, z + 2.1), (x, 3.2, z + 1.3), 0.22, "dark_steel")
        cylinder("tank_gauge", 0.42, 0.18, (0, 6.85, z), "warning", 16)
        cylinder("tank_vent", 0.25, 1.4, (2.5, 7.1, z), "dark_steel", 12)
        box("tank_label_panel", (2.8, 1.0, 0.12), (0, 4.0, z - 3.02), "warning")
    # Manifold, pipe bridge, valves and service ladder.
    for z in (-4.2, 4.2):
        beam("transfer_pipe", (-8.0, 1.3, z), (8.0, 1.3, z), 0.18, "warning", 12)
    for x in (-8.5, 8.5):
        cylinder("manifold_post", 0.25, 3.2, (x, 1.8, 0), "dark_steel", 12)
    box("control_cabinet", (3.2, 3.0, 2.2), (0, 1.9, -7.0), "steel")
    box("control_glass", (1.2, 1.2, 0.12), (0, 2.2, -8.16), "glass")
    for x in (-1.2, 1.2):
        cylinder("valve_wheel", 0.55, 0.12, (x, 1.6, -5.4), "warning", 12, axis=(1, 0, 0))
    sphere("snow_drift", (3.0, 0.6, 1.8), (-9.0, 0.2, 6.0), "snow")
    sphere("snow_drift", (2.5, 0.5, 1.5), (9.0, 0.15, -6.0), "snow")
    export_scene(scene, OUT / "cryogenic_fuel_depot.glb")


def build_field_laboratory():
    scene, box, cylinder, sphere, beam, arch = scene_builder()
    # Compact raised polar science block with a glazed observation bay.
    box("lab_concrete_plinth", (27, 0.8, 22), (0, 0.4, 0), "concrete")
    box("lab_main_shell", (22, 6.8, 16), (0, 4.0, 1), "steel")
    box("lab_roof_cap", (24, 0.55, 18), (0, 7.65, 1), "snow")
    box("lab_front_glazing", (13, 3.2, 0.18), (0, 4.6, -7.12), "glass")
    for x in (-7.2, -4.8, -2.4, 0, 2.4, 4.8, 7.2):
        box("lab_glazing_mullion", (0.16, 3.5, 0.28), (x, 4.6, -7.25), "light_steel")
    for x in (-8, 8):
        box("lab_side_window", (0.16, 1.5, 3.4), (x, 4.5, 1), "glass")
        box("lab_side_frame", (0.35, 1.8, 3.8), (x * 1.01, 4.5, 1), "light_steel")
    box("lab_airlock_base", (5.2, 0.4, 4.6), (0, 0.9, -11.2), "concrete")
    box("lab_airlock", (4.4, 3.1, 3.8), (0, 2.65, -11.2), "light_steel")
    box("lab_airlock_roof", (5.0, 0.3, 4.4), (0, 4.35, -11.2), "dark_steel")
    for x in (-9.5, 9.5):
        cylinder("lab_vent_stack", 0.42, 2.8, (x, 8.9, 5), "dark_steel", 16)
        cylinder("lab_vent_cap", 0.62, 0.2, (x, 10.35, 5), "warning", 16)
    for x in (-10, 10):
        beam("lab_external_pipe", (x, 1.2, -5), (x, 1.2, 7), 0.12, "warning")
    for x in (-9, 9):
        box("lab_snow_guard", (1.2, 0.5, 2.0), (x, 0.7, -8), "snow")
    export_scene(scene, OUT / "field_laboratory.glb")


def build_communications_hub():
    scene, box, cylinder, sphere, beam, arch = scene_builder()
    box("comms_foundation", (24, 0.8, 20), (0, 0.4, 0), "concrete")
    box("comms_control_module", (16, 5.8, 13), (0, 3.7, 1), "dark_steel")
    box("comms_roof", (18, 0.5, 15), (0, 6.85, 1), "snow")
    box("comms_front_glass", (8, 2.4, 0.16), (0, 4.0, -5.62), "glass")
    for x in (-4.5, -2.25, 0, 2.25, 4.5):
        box("comms_window_frame", (0.14, 2.8, 0.24), (x, 4.0, -5.78), "light_steel")
    # Three differently sized antenna masts with cross arms and dish reflectors.
    for x, height in [(-8.5, 15.0), (0.0, 21.0), (8.5, 13.0)]:
        cylinder("comms_mast", 0.22, height, (x, height * 0.5, 5.0), "light_steel", 12)
        for y in (height * 0.55, height * 0.78):
            beam("comms_crossarm", (x - 2.0, y, 5), (x + 2.0, y, 5), 0.1, "warning", 8)
        sphere("comms_beacon", (0.35, 0.5, 0.35), (x, height + 0.2, 5), "warning", 2)
    cylinder("comms_dish_pole", 0.18, 5.0, (-5.0, 8.0, -5.0), "dark_steel", 12)
    sphere("comms_dish", (2.2, 1.8, 0.35), (-5.0, 10.5, -5.0), "ice", 3)
    box("comms_generator", (4.2, 2.4, 3.2), (10.0, 1.6, -6.0), "steel")
    for x in (-10.5, 10.5):
        cylinder("comms_cable_reel", 0.8, 0.45, (x, 1.0, 0), "warning", 16, axis=(1, 0, 0))
    export_scene(scene, OUT / "communications_hub.glb")


def build_geothermal_plant():
    scene, box, cylinder, sphere, beam, arch = scene_builder()
    box("geo_containment_slab", (30, 0.8, 24), (0, 0.4, 0), "concrete")
    box("geo_turbine_hall", (18, 7.0, 14), (-4, 4.3, 1), "steel")
    box("geo_hall_roof", (20, 0.5, 16), (-4, 8.05, 1), "dark_steel")
    box("geo_service_bay", (8, 4.8, 10), (10, 3.2, 3), "light_steel")
    box("geo_service_roof", (9, 0.45, 11), (10, 5.85, 3), "snow")
    for x in (-10, -5, 0):
        box("geo_window", (2.4, 1.4, 0.14), (x, 5.2, -6.12), "glass")
    # Insulated steam risers, heat exchangers and pipe bridges.
    for x, z, height in [(-12, -8, 12), (1, -8, 10), (12, 9, 14)]:
        cylinder("geo_steam_stack", 0.85, height, (x, height * 0.5, z), "light_steel", 20)
        cylinder("geo_stack_collar", 1.05, 0.35, (x, height - 0.3, z), "warning", 20)
        sphere("geo_snow_cap", (1.0, 0.25, 1.0), (x, height + 0.1, z), "snow", 2)
    for z in (-4, 0, 4):
        beam("geo_transfer_pipe", (-13, 2.0, z), (13, 2.0, z), 0.22, "warning", 12)
    for x in (-11, 11):
        cylinder("geo_valve_wheel", 0.75, 0.16, (x, 2.0, -2), "warning", 16, axis=(1, 0, 0))
    box("geo_transformer", (5.0, 3.2, 4.0), (10.0, 1.9, -8.0), "dark_steel")
    for x in (8.0, 10.0, 12.0):
        beam("geo_power_line", (x, 5.5, -8), (x, 8.0, -8), 0.08, "light_steel", 8)
    export_scene(scene, OUT / "geothermal_plant.glb")


def build_ice_processing_plant():
    scene, box, cylinder, sphere, beam, arch = scene_builder()
    box("ice_plant_foundation", (32, 0.8, 25), (0, 0.4, 0), "concrete")
    box("ice_processing_hall", (20, 7.5, 17), (-3, 4.55, 1), "light_steel")
    box("ice_hall_roof", (22, 0.55, 19), (-3, 8.55, 1), "snow")
    box("ice_loading_bay", (9, 5.2, 12), (11, 3.4, 3), "steel")
    box("ice_loading_roof", (10, 0.45, 13), (11, 6.25, 3), "dark_steel")
    box("ice_loading_door", (5.8, 4.0, 0.16), (11, 3.0, -3.12), "dark_steel")
    for x in (-9, -4, 1):
        box("ice_plant_window", (2.4, 1.6, 0.14), (x, 5.3, -7.62), "glass")
    # Conveyor, crusher drums and insulated water tanks.
    for x in (-10, -5, 0, 5, 10):
        cylinder("ice_crusher_drum", 1.0, 3.0, (x, 2.2, 9), "dark_steel", 20, axis=(1, 0, 0))
    beam("ice_conveyor_frame", (-12, 2.6, 9), (12, 4.8, 9), 0.24, "warning", 10)
    for x in (-10, 10):
        cylinder("ice_water_tank", 2.0, 6.5, (x, 3.7, -9), "ice", 24)
        cylinder("ice_tank_top", 2.1, 0.25, (x, 7.0, -9), "light_steel", 24)
    for x in (-13, 13):
        box("ice_plant_guard", (0.7, 1.2, 10), (x, 0.9, 0), "warning")
    export_scene(scene, OUT / "ice_processing_plant.glb")


def build_polar_greenhouse():
    scene, box, cylinder, sphere, beam, arch = scene_builder()
    box("greenhouse_base", (28, 0.7, 20), (0, 0.35, 0), "concrete")
    # Long insulated lower walls and a segmented glazed pitched roof.
    box("greenhouse_left_wall", (1.0, 3.2, 18), (-13, 2.0, 0), "steel")
    box("greenhouse_right_wall", (1.0, 3.2, 18), (13, 2.0, 0), "steel")
    box("greenhouse_back_wall", (25, 3.2, 1.0), (0, 2.0, 8.5), "light_steel")
    box("greenhouse_front_wall", (25, 3.2, 1.0), (0, 2.0, -8.5), "light_steel")
    for x in (-10, -6, -2, 2, 6, 10):
        roof = trimesh.creation.box(extents=(5.7, 0.22, 19))
        angle = math.radians(27) * (1 if x > 0 else -1)
        roof.apply_transform(trimesh.transformations.rotation_matrix(angle, [0, 0, 1]))
        roof.apply_translation((x * 0.5, 5.2, 0))
        roof.visual = TextureVisuals(material=MATERIALS["glass"])
        scene.add_geometry(roof, node_name=f"greenhouse_roof_glass_{x}", geom_name=f"greenhouse_roof_glass_{x}")
    for x in (-9, -3, 3, 9):
        box("greenhouse_grow_bed", (3.2, 0.8, 13), (x, 1.1, 0), "dark_steel")
        for z in (-5, -2.5, 0, 2.5, 5):
            sphere("greenhouse_crop_cluster", (0.65, 0.5, 0.65), (x, 1.9, z), "ice", 2)
    box("greenhouse_airlock", (5.0, 3.0, 3.6), (0, 1.9, -11.0), "steel")
    box("greenhouse_airlock_roof", (5.6, 0.3, 4.0), (0, 3.55, -11.0), "snow")
    for x in (-11, 11):
        cylinder("greenhouse_vent", 0.32, 2.2, (x, 4.4, 7), "light_steel", 12)
    export_scene(scene, OUT / "polar_greenhouse.glb")


if __name__ == "__main__":
    build_hangar()
    build_barracks()
    build_radar_station()
    build_fuel_depot()
    build_field_laboratory()
    build_communications_hub()
    build_geothermal_plant()
    build_ice_processing_plant()
    build_polar_greenhouse()
    for path in sorted(OUT.glob("*.glb")):
        loaded = trimesh.load(path, force="scene")
        geometry = [g for g in loaded.geometry.values() if isinstance(g, trimesh.Trimesh)]
        print(f"{path.name}: {len(geometry)} mesh parts, {sum(len(g.faces) for g in geometry):,} triangles, {path.stat().st_size:,} bytes")
