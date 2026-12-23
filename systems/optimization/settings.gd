extends RefCounted

## Player options, saved on the device.

const PATH := "user://settings.cfg"
const QUALITY_NAMES := ["منخفضة", "متوسطة", "عالية"]
const SENSITIVITY_NAMES := ["بطيئة", "عادية", "سريعة"]

static func read(key: String, fallback: int) -> int:
	var file := ConfigFile.new()
	file.load(PATH)
	return int(file.get_value("game", key, fallback))

static func write(key: String, value: int) -> void:
	var file := ConfigFile.new()
	file.load(PATH)
	file.set_value("game", key, value)
	file.save(PATH)

## Vivid, warm mobile-shooter colour grade over the polar sky.
## quality: 0 low, 1 medium, 2 high. Bloom is skipped on low to protect weak phones.
static func environment(quality: int = 1) -> Environment:
	var env := Environment.new()
	var heavens := ProceduralSkyMaterial.new()
	# Fixed polar-blue palette: never derive sky hues from camera/player transforms.
	heavens.sky_top_color = Color("#287FBD")
	heavens.sky_horizon_color = Color("#B8D9EB")
	heavens.sky_curve = 0.18
	heavens.ground_horizon_color = Color("#C8DDEA")
	heavens.ground_bottom_color = Color("#789AB4")
	heavens.ground_curve = 0.05
	heavens.sun_angle_max = 32.0
	heavens.sun_curve = 0.12
	var sky := Sky.new()
	sky.sky_material = heavens
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#B9D0E2")
	env.ambient_light_energy = 0.50
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.99
	# Disable global colour grading: material albedo remains the authored colour.
	env.adjustment_enabled = false
	if quality >= 1:
		# Soft bloom on bright snow, sun glints and muzzle flashes.
		env.glow_enabled = true
		env.glow_intensity = 0.28
		env.glow_strength = 0.62
		env.glow_bloom = 0.015
		env.glow_hdr_threshold = 1.35
		env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	env.fog_enabled = true
	env.fog_light_color = Color("#C5DDEC")
	env.fog_density = 0.00058
	env.fog_sky_affect = 0.04
	return env

## Round, soft-edged dot (snowflakes, muzzle flash, footprints): no hard square edges.
static var _dot: Texture2D
static func soft_dot() -> Texture2D:
	if _dot == null:
		var fade := Gradient.new()
		fade.set_color(0, Color(1, 1, 1, 1))
		fade.set_color(1, Color(1, 1, 1, 0))
		fade.add_point(0.45, Color(1, 1, 1, 0.85))
		var texture := GradientTexture2D.new()
		texture.gradient = fade
		texture.fill = GradientTexture2D.FILL_RADIAL
		texture.fill_from = Vector2(0.5, 0.5)
		texture.fill_to = Vector2(0.5, 0.0)
		texture.width = 64
		texture.height = 64
		_dot = texture
	return _dot

static func sun(quality: int) -> DirectionalLight3D:
	var light := DirectionalLight3D.new()
	light.rotation = Vector3(-0.66, 0.52, 0)
	light.light_color = Color(1.0, 0.985, 0.96)
	light.light_energy = 0.92
	light.shadow_enabled = quality == 2
	light.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS if quality == 2 else DirectionalLight3D.SHADOW_ORTHOGONAL
	light.directional_shadow_max_distance = [0.0, 90.0, 220.0][clampi(quality, 0, 2)]
	light.shadow_normal_bias = 1.4
	light.shadow_blur = 1.6
	return light

static func apply_performance(viewport: Viewport, quality: int) -> void:
	viewport.scaling_3d_scale = [0.65, 0.8, 1.0][quality]
	viewport.msaa_3d = Viewport.MSAA_2X if quality == 2 else Viewport.MSAA_DISABLED
	Engine.max_fps = 60

## Cheap round shadow under a fighter.
static func blob_shadow() -> MeshInstance3D:
	var fade := Gradient.new()
	fade.set_color(0, Color(0, 0.05, 0.15, 0.55))
	fade.set_color(1, Color(0, 0.05, 0.15, 0.0))
	var texture := GradientTexture2D.new()
	texture.gradient = fade
	texture.fill = GradientTexture2D.FILL_RADIAL
	texture.fill_from = Vector2(0.5, 0.5)
	texture.fill_to = Vector2(0.5, 0.0)
	var paint := StandardMaterial3D.new()
	paint.albedo_texture = texture
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var plane := PlaneMesh.new()
	plane.size = Vector2(0.9, 0.9)
	plane.material = paint
	var shadow := MeshInstance3D.new()
	shadow.mesh = plane
	shadow.position.y = 0.03
	return shadow
