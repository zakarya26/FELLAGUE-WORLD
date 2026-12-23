extends SubViewportContainer
class_name FellagueVehicleGaragePreview3D

## Procedural concept preview used until approved production vehicle meshes are added.
## This is explicitly a garage visualization placeholder, not a drivable vehicle asset.

var _viewport: SubViewport
var _vehicle_root: Node3D
var _body_material: StandardMaterial3D
var _rim_material: StandardMaterial3D
var _dragging := false
var _last_pointer := Vector2.ZERO
var _auto_rotate := true
var _vehicle_id := ""

const PAINT_COLORS := {
	"factory_white": Color("dce5e9"),
	"arctic_blue": Color("4b9ec4"),
	"forest_green": Color("315d4a"),
	"desert_tan": Color("b99b68"),
	"signal_red": Color("b8443c"),
	"graphite": Color("4d5962"),
	"matte_black": Color("20272d")
}
const RIM_COLORS := {
	"factory": Color("aeb8bf"),
	"black": Color("202329"),
	"bronze": Color("98704b"),
	"white": Color("e5e8e8")
}

func _ready() -> void:
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_STOP
	custom_minimum_size = Vector2(0, 150)
	_build_preview()

func _process(delta: float) -> void:
	if _auto_rotate and not _dragging and is_instance_valid(_vehicle_root):
		_vehicle_root.rotate_y(delta * 0.28)

func _build_preview() -> void:
	_viewport = SubViewport.new()
	_viewport.size = Vector2i(900, 360)
	_viewport.transparent_bg = false
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(_viewport)
	var world := Node3D.new()
	_viewport.add_child(world)
	var camera := Camera3D.new()
	camera.position = Vector3(4.8, 3.0, 6.8)
	camera.look_at(Vector3(0, 0.65, 0), Vector3.UP)
	camera.fov = 38.0
	world.add_child(camera)
	var key_light := DirectionalLight3D.new()
	key_light.rotation_degrees = Vector3(-48, -32, 0)
	key_light.light_energy = 1.25
	world.add_child(key_light)
	var fill_light := OmniLight3D.new()
	fill_light.position = Vector3(-3, 2.0, 2.0)
	fill_light.light_energy = 0.65
	fill_light.omni_range = 8.0
	world.add_child(fill_light)
	var environment := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("101e2a")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("9fb4c5")
	env.ambient_light_energy = 0.65
	environment.environment = env
	world.add_child(environment)
	var floor_mesh := MeshInstance3D.new()
	var floor := PlaneMesh.new()
	floor.size = Vector2(12, 12)
	floor_mesh.mesh = floor
	var floor_mat := StandardMaterial3D.new()
	floor_mat.albedo_color = Color("263744")
	floor_mat.roughness = 0.82
	floor_mesh.material_override = floor_mat
	floor_mesh.position.y = -0.04
	world.add_child(floor_mesh)
	_vehicle_root = Node3D.new()
	world.add_child(_vehicle_root)
	_create_concept_vehicle()
	_set_preview_text_overlay()

func _create_concept_vehicle() -> void:
	_body_material = _material(Color("dce5e9"), 0.38, 0.25)
	_rim_material = _material(Color("aeb8bf"), 0.55, 0.05)
	_add_box("Lower chassis", Vector3(2.65, 0.48, 1.28), Vector3(0, 0.63, 0), _body_material)
	_add_box("Front hood", Vector3(0.78, 0.22, 1.22), Vector3(0.88, 0.91, 0), _body_material)
	_add_box("Rear deck", Vector3(0.48, 0.20, 1.2), Vector3(-1.02, 0.91, 0), _body_material)
	var cabin_mat := _material(Color("344b5a"), 0.25, 0.12)
	_add_box("Cabin", Vector3(1.22, 0.64, 1.05), Vector3(-0.05, 1.17, 0), _body_material)
	_add_box("Windshield", Vector3(0.045, 0.43, 0.91), Vector3(0.59, 1.2, 0), cabin_mat, Vector3(0, 0, -13))
	_add_box("Rear window", Vector3(0.045, 0.4, 0.88), Vector3(-0.68, 1.2, 0), cabin_mat, Vector3(0, 0, 13))
	_add_box("Front bumper", Vector3(0.16, 0.16, 1.36), Vector3(1.39, 0.48, 0), _material(Color("aeb8bf"), 0.62))
	_add_box("Rear bumper", Vector3(0.16, 0.16, 1.36), Vector3(-1.39, 0.48, 0), _material(Color("aeb8bf"), 0.62))
	var lamp_mat := _material(Color("fff0bd"), 0.22, 0.0, true)
	_add_box("Left headlamp", Vector3(0.05, 0.12, 0.25), Vector3(1.405, 0.77, -0.43), lamp_mat)
	_add_box("Right headlamp", Vector3(0.05, 0.12, 0.25), Vector3(1.405, 0.77, 0.43), lamp_mat)
	var tire_mat := _material(Color("171c20"), 0.94)
	for x in [-0.88, 0.91]:
		for z in [-0.7, 0.7]:
			_add_wheel(Vector3(x, 0.43, z), tire_mat)
	_add_box("Display stripe", Vector3(0.035, 0.025, 1.2), Vector3(-0.25, 1.493, 0), _material(Color("d2b45c"), 0.48))

func _add_wheel(at: Vector3, tire_mat: StandardMaterial3D) -> void:
	var tire := MeshInstance3D.new()
	var cylinder := CylinderMesh.new()
	cylinder.top_radius = 0.37
	cylinder.bottom_radius = 0.37
	cylinder.height = 0.22
	cylinder.radial_segments = 20
	tire.mesh = cylinder
	tire.material_override = tire_mat
	tire.position = at
	tire.rotation_degrees.z = 90
	_vehicle_root.add_child(tire)
	var rim := MeshInstance3D.new()
	var rim_mesh := CylinderMesh.new()
	rim_mesh.top_radius = 0.21
	rim_mesh.bottom_radius = 0.21
	rim_mesh.height = 0.235
	rim_mesh.radial_segments = 16
	rim.mesh = rim_mesh
	rim.material_override = _rim_material
	rim.position = at
	rim.rotation_degrees.z = 90
	_vehicle_root.add_child(rim)

func _add_box(label: String, dimensions: Vector3, at: Vector3, mat: StandardMaterial3D, rotation: Vector3 = Vector3.ZERO) -> void:
	var part := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = dimensions
	part.mesh = box
	part.material_override = mat
	part.position = at
	part.rotation_degrees = rotation
	part.name = label
	_vehicle_root.add_child(part)

func _material(color: Color, roughness: float, metallic: float = 0.0, emission: bool = false) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = roughness
	mat.metallic = metallic
	if emission:
		mat.emission_enabled = true
		mat.emission = color
	return mat

func set_vehicle_appearance(vehicle_id: String, paint_id: String, rim_id: String, decal_id: String) -> void:
	_vehicle_id = vehicle_id
	if is_instance_valid(_body_material):
		_body_material.albedo_color = PAINT_COLORS.get(paint_id, PAINT_COLORS["factory_white"])
	if is_instance_valid(_rim_material):
		_rim_material.albedo_color = RIM_COLORS.get(rim_id, RIM_COLORS["factory"])
	if is_instance_valid(_vehicle_root):
		var stripe := _vehicle_root.get_node_or_null("Display stripe") as MeshInstance3D
		if is_instance_valid(stripe):
			stripe.visible = decal_id != "none"
			var stripe_mat := stripe.material_override as StandardMaterial3D
			if decal_id == "arctic_rescue":
				stripe_mat.albedo_color = Color("e7f1f4")
			elif decal_id == "field_ops":
				stripe_mat.albedo_color = Color("d4a83e")
			else:
				stripe_mat.albedo_color = Color("b84b43")

func _set_preview_text_overlay() -> void:
	# The panel supplies the explanatory label; keep the 3D viewport free of UI.
	pass

func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_dragging = event.pressed
		_last_pointer = event.position
		accept_event()
	elif event is InputEventScreenTouch:
		_dragging = event.pressed
		_last_pointer = event.position
		accept_event()
	elif event is InputEventMouseMotion and _dragging:
		_rotate_from_pointer(event.position)
	elif event is InputEventScreenDrag:
		_rotate_from_pointer(event.position)

func _rotate_from_pointer(position: Vector2) -> void:
	if not is_instance_valid(_vehicle_root):
		return
	var delta_x := position.x - _last_pointer.x
	_vehicle_root.rotate_y(delta_x * 0.012)
	_last_pointer = position
	accept_event()
