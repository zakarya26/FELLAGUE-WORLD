extends RefCounted

## Ground height and surface type for the whole world. Pure and deterministic:
## the same (x, z) always gives the same answer, so neighbouring chunks meet
## exactly and there can never be a gap between them.

const MapData = preload("res://systems/world/world_generation/map_data.gd")

const SNOW := 0
const ICE := 1
const ROCK := 2

static var _hills: FastNoiseLite
static var _ridge: FastNoiseLite
static var _crags: FastNoiseLite
static var _alpine: FastNoiseLite
static var _fracture: FastNoiseLite
static var _wind: FastNoiseLite
static var _ice_swell: FastNoiseLite
static var _valley: FastNoiseLite
static var _warp: FastNoiseLite
static var _detail: FastNoiseLite
static var _dunes: FastNoiseLite
static var _icy: FastNoiseLite
static var _tone: FastNoiseLite
static var _elev: Array = []
static var _amp: Array = []
static var _mtn: Array = []
static var _val: Array = []
static var _ice_level: Array = []
static var _tints: Array = []

static func _make(seed_value: int, frequency: float, octaves: int, fractal: FastNoiseLite.FractalType) -> FastNoiseLite:
	var noise := FastNoiseLite.new()
	noise.seed = seed_value
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = frequency
	noise.fractal_type = fractal
	noise.fractal_octaves = octaves
	noise.fractal_gain = 0.5
	noise.fractal_lacunarity = 2.0
	return noise

static func _prepare() -> void:
	if _hills != null:
		return
	_hills = _make(11, 0.0027, 5, FastNoiseLite.FRACTAL_FBM)
	_ridge = _make(23, 0.0022, 4, FastNoiseLite.FRACTAL_RIDGED)
	# Secondary alpine relief breaks broad procedural peaks into sharper, eroded ridgelines.
	_crags = _make(97, 0.012, 4, FastNoiseLite.FRACTAL_RIDGED)
	# Long Antarctic mountain chains and glacial structures use distinct scales.
	_alpine = _make(109, 0.00072, 5, FastNoiseLite.FRACTAL_RIDGED)
	_fracture = _make(127, 0.0031, 3, FastNoiseLite.FRACTAL_RIDGED)
	_wind = _make(139, 0.0009, 3, FastNoiseLite.FRACTAL_FBM)
	_ice_swell = _make(149, 0.00048, 4, FastNoiseLite.FRACTAL_FBM)
	_valley = _make(37, 0.0011, 1, FastNoiseLite.FRACTAL_NONE)
	_warp = _make(41, 0.002, 2, FastNoiseLite.FRACTAL_FBM)
	_detail = _make(53, 0.022, 3, FastNoiseLite.FRACTAL_FBM)
	_dunes = _make(67, 0.02, 1, FastNoiseLite.FRACTAL_NONE)
	_icy = _make(79, 0.007, 2, FastNoiseLite.FRACTAL_FBM)
	_tone = _make(83, 0.11, 1, FastNoiseLite.FRACTAL_NONE)
	for row in MapData.ROWS:
		_elev.append([])
		_amp.append([])
		_mtn.append([])
		_val.append([])
		_ice_level.append([])
		_tints.append([])
		for col in MapData.COLS:
			var info: Dictionary = MapData.INFO[MapData.GRID[row][col]]
			_elev[row].append(float(info["elev"]))
			_amp[row].append(float(info["amp"]))
			_mtn[row].append(float(info["mtn"]))
			_val[row].append(float(info["val"]))
			_ice_level[row].append(float(info["ice"]))
			_tints[row].append(info["tint"])

## Smooth blend of a per-zone table, sampled at cell-centre coordinates (u, v).
static func _blend(table: Array, u: float, v: float) -> float:
	u = clampf(u, 0.0, MapData.COLS - 1.001)
	v = clampf(v, 0.0, MapData.ROWS - 1.001)
	var i := int(u)
	var j := int(v)
	var fu := u - i
	var fv := v - j
	fu = fu * fu * (3.0 - 2.0 * fu)
	fv = fv * fv * (3.0 - 2.0 * fv)
	var top: float = lerpf(table[j][i], table[j][i + 1], fu)
	var bottom: float = lerpf(table[j + 1][i], table[j + 1][i + 1], fu)
	return lerpf(top, bottom, fv)

static func tint_at(x: float, z: float) -> Color:
	_prepare()
	var u := clampf((x - MapData.ORIGIN.x) / MapData.ZONE - 0.5, 0.0, MapData.COLS - 1.001)
	var v := clampf((z - MapData.ORIGIN.y) / MapData.ZONE - 0.5, 0.0, MapData.ROWS - 1.001)
	var i := int(u)
	var j := int(v)
	var fu := u - i
	var fv := v - j
	var top: Color = (_tints[j][i] as Color).lerp(_tints[j][i + 1], fu)
	var bottom: Color = (_tints[j + 1][i] as Color).lerp(_tints[j + 1][i + 1], fu)
	return top.lerp(bottom, fv)

## 0 at a point of interest (gentle ground for buildings), 1 in the wilderness around it.
static func _wild(x: float, z: float) -> float:
	# POI compounds are radial so the terrain never exposes square loading-cell edges.
	var zone_id := MapData.zone_at(x, z)
	if zone_id == 0:
		return 1.0
	# Relief returns naturally beyond each radial compound pad.
	return smoothstep(0.0, 320.0, MapData.poi_gap(Vector2(x, z), zone_id))

## Flat construction pad inside each marked POI, with a broad smooth shoulder.
static func _build_pad_weight(x: float, z: float) -> float:
	var zone_id := MapData.zone_at(x, z)
	if zone_id == 0:
		return 0.0
	# Keep only the central compound core level. A broad, noise-warped radial
	# shoulder blends it into the natural Antarctic landform without a visible square.
	var centre := MapData.center(zone_id)
	var edge_warp := _warp.get_noise_2d(x + 211.0, z - 89.0) * 24.0 + _detail.get_noise_2d(x - 127.0, z + 313.0) * 12.0
	var distance := maxf(Vector2(x, z).distance_to(centre) + edge_warp, 0.0)
	return 1.0 - smoothstep(280.0, 620.0, distance)

## Ground height anywhere in the world, in metres.
static func height(x: float, z: float) -> float:
	_prepare()
	var u := (x - MapData.ORIGIN.x) / MapData.ZONE - 0.5
	var v := (z - MapData.ORIGIN.y) / MapData.ZONE - 0.5
	var elev := _blend(_elev, u, v)
	var amp := _blend(_amp, u, v)
	var mtn := _blend(_mtn, u, v)
	var val := _blend(_val, u, v)
	# domain warp bends ridges and valleys so nothing looks like a grid
	var wx := x + _warp.get_noise_2d(x, z) * 55.0
	var wz := z + _warp.get_noise_2d(x + 517.0, z - 313.0) * 55.0
	var h := elev + _hills.get_noise_2d(wx, wz) * amp
	var ice_region := clampf(_blend(_ice_level, u, v), 0.0, 1.0)
	var wild := 1.0
	if mtn > 0.5 or val > 0.5 or ice_region > 0.18:
		wild = _wild(x, z)
	if mtn > 0.5 or val > 0.5:
		if mtn > 0.5:
			var ridge := clampf((_ridge.get_noise_2d(wx, wz) + 1.0) * 0.5, 0.0, 1.0)
			var backbone := clampf((_alpine.get_noise_2d(wx, wz) + 1.0) * 0.5, 0.0, 1.0)
			# Broad uplift builds long mountain chains; the second ridge field creates sharp alpine crests.
			h += pow(backbone, 1.45) * mtn * 2.15 * wild
			h += pow(ridge, 1.55) * mtn * 3.1 * wild
			# Fine-scale crags remain subordinate to the main mountain silhouette.
			h += _crags.get_noise_2d(wx * 1.25, wz * 1.25) * minf(mtn * 0.12, 18.0) * wild
		if val > 0.5:
			var cut := 1.0 - smoothstep(0.0, 0.19, absf(_valley.get_noise_2d(wx, wz)))
			# Deep, narrow troughs carve glacier valleys and fjord-like cuts through the ranges.
			h -= cut * cut * val * 2.8 * wild
	# Slow ice-sheet undulation and branching crevasse channels; both fade near compounds.
	if ice_region > 0.18:
		var ice_weight := smoothstep(0.18, 0.72, ice_region) * wild
		h += _ice_swell.get_noise_2d(wx, wz) * 4.5 * ice_weight
		var fracture := absf(_fracture.get_noise_2d(wx, wz))
		var fracture_line := 1.0 - smoothstep(0.012, 0.052, fracture)
		var fracture_variation := 0.65 + 0.35 * ((_detail.get_noise_2d(x * 1.7, z * 1.7) + 1.0) * 0.5)
		h -= fracture_line * fracture_variation * 8.5 * ice_weight
	h += _detail.get_noise_2d(x, z) * (0.45 + amp * 0.08)
	# wind-blown snow ripples on open flat ground
	var ripple := clampf((amp - 1.0) / 3.0, 0.0, 1.0) * clampf((5.0 - amp) / 2.0, 0.0, 1.0)
	if ripple > 0.0:
		h += _dunes.get_noise_2d(x * 0.35, z) * 0.45 * ripple
	# Wind-aligned sastrugi: low relief, elongated snow ridges rather than random bumps.
	var wind_ridges := _wind.get_noise_2d(x * 0.012 + z * 0.004, z * 0.003 - x * 0.001)
	h += wind_ridges * clampf((3.5 - amp) / 3.5, 0.0, 1.0) * 1.15
	# Construction POIs blend toward their zone elevation through the warped radial
	# shoulder, preserving buildable ground without a visible square cell edge.
	var zone_id := MapData.zone_at(x, z)
	if zone_id != 0:
		var pad_weight := _build_pad_weight(x, z)
		if pad_weight > 0.0:
			var pad_height := float(MapData.INFO[zone_id]["elev"])
			h = lerpf(h, pad_height, pad_weight)
	# Continuous perimeter mountain ramp: rises sharply during the final 650 m.
	# The ramp is part of the height function, so neighbouring streamed chunks match.
	var edge_x := minf(x - MapData.ORIGIN.x, MapData.ORIGIN.x + MapData.COLS * MapData.ZONE - x)
	var edge_z := minf(z - MapData.ORIGIN.y, MapData.ORIGIN.y + MapData.ROWS * MapData.ZONE - z)
	var edge_distance := minf(edge_x, edge_z)
	var rim := 1.0 - smoothstep(0.0, 680.0, edge_distance)
	var rim_noise := _ridge.get_noise_2d(wx * 0.55, wz * 0.55) * 22.0
	h += pow(rim, 1.35) * (360.0 + rim_noise)
	# Continue the cliff face outside the playable boundary for a seamless distant silhouette.
	var out := maxf(maxf(MapData.ORIGIN.x - x, x - (MapData.ORIGIN.x + MapData.COLS * MapData.ZONE)), maxf(MapData.ORIGIN.y - z, z - (MapData.ORIGIN.y + MapData.ROWS * MapData.ZONE)))
	if out > 0.0:
		h += out * 0.9 + out * out * 0.004
	return h

## Upward component of the surface normal: 1 flat, 0 vertical.
static func normal_y(x: float, z: float, step: float = 1.5) -> float:
	var dx := height(x - step, z) - height(x + step, z)
	var dz := height(x, z - step) - height(x, z + step)
	return 2.0 * step / sqrt(dx * dx + dz * dz + 4.0 * step * step)

static func _ice_threshold(x: float, z: float) -> float:
	var u := (x - MapData.ORIGIN.x) / MapData.ZONE - 0.5
	var v := (z - MapData.ORIGIN.y) / MapData.ZONE - 0.5
	return _blend(_ice_level, u, v) * 0.55

## SNOW or ICE at a point whose height and normal are already known.
static func classify(x: float, z: float, h: float, ny: float) -> int:
	_prepare()
	# The world uses snow and ice only: no exposed-rock surface classification.
	var steep := 1.0 - ny
	if steep < 0.05 and (_icy.get_noise_2d(x, z) + 1.0) * 0.5 < _ice_threshold(x, z):
		return ICE
	return SNOW

## Glare ice underfoot (used for slipping).
static func is_ice(x: float, z: float) -> bool:
	var h := height(x, z)
	return classify(x, z, h, normal_y(x, z)) == ICE

## Vertex colour of the ground: snow and glare ice blended smoothly.
static func color_at(x: float, z: float, h: float, ny: float) -> Color:
	_prepare()
	var steep := 1.0 - ny
	var base := tint_at(x, z)
	# Cool, slightly varied snow avoids a flat overexposed white surface.
	var snow := Color(0.89, 0.94, 0.99).lerp(base, 0.08)
	var altitude_cool := clampf((h - 35.0) / 150.0, 0.0, 0.38)
	snow = snow.lerp(Color(0.82, 0.90, 0.98), altitude_cool)
	var threshold := _ice_threshold(x, z)
	var ice_n := (_icy.get_noise_2d(x, z) + 1.0) * 0.5
	var ice_w := (1.0 - smoothstep(threshold - 0.06, threshold + 0.02, ice_n)) * (1.0 - smoothstep(0.03, 0.07, steep))
	var ice := Color(0.16, 0.55, 0.84).lerp(base, 0.08)
	# Blue crevasse walls and wind-scoured hard snow add natural polar surface variation.
	var fracture := absf(_fracture.get_noise_2d(x, z))
	var crevasse_w := (1.0 - smoothstep(0.012, 0.052, fracture)) * smoothstep(0.18, 0.72, _blend(_ice_level, (x - MapData.ORIGIN.x) / MapData.ZONE - 0.5, (z - MapData.ORIGIN.y) / MapData.ZONE - 0.5))
	ice = ice.lerp(Color(0.025, 0.105, 0.19), crevasse_w * 0.76)
	var wind_scour := clampf((_wind.get_noise_2d(x * 0.012 + z * 0.004, z * 0.003 - x * 0.001) + 0.15) * 0.28, 0.0, 0.12)
	snow = snow.lerp(Color(0.76, 0.84, 0.92), wind_scour)
	# No bare-rock tint: mountain slopes remain snow-covered.
	var colour := snow.lerp(ice, ice_w)
	# Two scales of restrained albedo variation add snow/ice surface texture
	# without relying on harsh lighting or a visible grid of vertex lines.
	var broad_tone := _detail.get_noise_2d(x, z) * 0.018
	var fine_tone := _tone.get_noise_2d(x, z) * 0.035
	var tone := broad_tone + fine_tone
	return Color(clampf(colour.r + tone, 0.0, 1.0), clampf(colour.g + tone, 0.0, 1.0), clampf(colour.b + tone, 0.0, 1.0))
