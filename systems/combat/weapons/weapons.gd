extends RefCounted

## Weapon data and the pure rules (spread, falloff). Nothing here touches the scene,
## so the same functions can run on a server: the client asks, the server decides.

const MODELS := {
	"ak": preload("res://assets/weapons/rifle.glb"),
	"smg": preload("res://assets/weapons/smg.glb"),
	"shotgun": preload("res://assets/weapons/shotgun.glb"),
	"sniper": preload("res://assets/weapons/sniper.glb"),
	"pistol": preload("res://assets/weapons/pistol.glb"),
}

## slot 0 = primary, 1 = secondary. Angles in degrees, times in seconds.
## grip: where the hand holds the model (model space). back_mid/back_len: centre and length along the barrel, used to sling it on the back.
## pose: animation prefix. fov: zoom while aiming. move: speed multiplier.
const DEFS := {
	"ak": {"name": "AK", "slot": 0, "damage": 18.0, "head": 2.0, "rate": 0.11, "mag": 30, "reserve": 90, "reload": 2.2,
		"hip": 1.8, "ads": 0.25, "recoil": 1.0, "range": 120.0, "f0": 40.0, "f1": 100.0, "fmin": 0.6, "pellets": 1,
		"fov": 48.0, "move": 1.0, "pose": "Rifle_", "sound": 1.0, "muzzle": 0.63, "hold": 0.0, "grip": Vector3(0.0, -0.07, 0.02), "back_mid": 0.165, "back_len": 0.93},
	"smg": {"name": "SMG", "slot": 0, "damage": 12.0, "head": 1.8, "rate": 0.075, "mag": 35, "reserve": 105, "reload": 1.8,
		"hip": 2.4, "ads": 0.8, "recoil": 0.55, "range": 80.0, "f0": 15.0, "f1": 50.0, "fmin": 0.5, "pellets": 1,
		"fov": 52.0, "move": 1.08, "pose": "Rifle_", "sound": 1.25, "muzzle": 0.45, "hold": 0.0, "grip": Vector3(0.0, -0.075, 0.0), "back_mid": 0.08, "back_len": 0.7},
	"shotgun": {"name": "شوزن", "slot": 0, "damage": 9.0, "head": 1.5, "rate": 0.85, "mag": 6, "reserve": 24, "reload": 2.6,
		"hip": 4.5, "ads": 3.4, "recoil": 3.0, "range": 40.0, "f0": 6.0, "f1": 24.0, "fmin": 0.2, "pellets": 8,
		"fov": 56.0, "move": 0.95, "pose": "Rifle_", "sound": 0.55, "muzzle": 0.79, "hold": 0.0, "grip": Vector3(0.0, -0.05, 0.0), "back_mid": 0.22, "back_len": 1.14},
	"sniper": {"name": "قناص", "slot": 0, "damage": 82.0, "head": 2.5, "rate": 1.25, "mag": 5, "reserve": 20, "reload": 3.0,
		"hip": 6.0, "ads": 0.02, "recoil": 4.0, "range": 250.0, "f0": 250.0, "f1": 251.0, "fmin": 1.0, "pellets": 1,
		"fov": 16.0, "move": 0.88, "pose": "Rifle_", "sound": 0.7, "muzzle": 1.03, "hold": 0.0, "grip": Vector3(0.0, -0.05, 0.0), "back_mid": 0.325, "back_len": 1.41},
	"pistol": {"name": "مسدس", "slot": 1, "damage": 14.0, "head": 2.0, "rate": 0.22, "mag": 15, "reserve": 60, "reload": 1.6,
		"hip": 1.4, "ads": 0.5, "recoil": 0.7, "range": 70.0, "f0": 20.0, "f1": 60.0, "fmin": 0.55, "pellets": 1,
		"fov": 55.0, "move": 1.05, "pose": "Pistol_", "sound": 1.35, "muzzle": 0.16, "hold": 0.02, "grip": Vector3(0.0, -0.05, -0.035), "back_mid": 0.0, "back_len": 0.2},
}

## Deterministic cone: client and server get the same pellet from the same seed.
static func spread_direction(direction: Vector3, degrees: float, seed_value: int) -> Vector3:
	if degrees <= 0.001:
		return direction
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var angle := rng.randf() * TAU
	var radius := sqrt(rng.randf()) * tan(deg_to_rad(degrees))
	var side := direction.cross(Vector3.UP)
	if side.length() < 0.01:
		side = Vector3.RIGHT
	side = side.normalized()
	var up := side.cross(direction).normalized()
	return (direction + (side * cos(angle) + up * sin(angle)) * radius).normalized()

## Damage of one projectile after distance falloff (before body-part multiplier).
static func damage_at(def: Dictionary, distance: float) -> float:
	var span: float = maxf(float(def["f1"]) - float(def["f0"]), 0.01)
	var t := clampf((distance - float(def["f0"])) / span, 0.0, 1.0)
	return float(def["damage"]) * lerpf(1.0, float(def["fmin"]), t)

static func shot_seed(shooter_id: int, shot_number: int, pellet: int) -> int:
	return hash([shooter_id, shot_number, pellet])
