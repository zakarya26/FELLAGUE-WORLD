extends RefCounted
class_name SurfaceImpactVisuals

## Presentation presets only. This class never decides collision, penetration, or damage.
const SURFACE_TINTS := {
	"glass": Color(0.72, 0.9, 1.0, 0.78),
	"wood": Color(0.48, 0.29, 0.14, 1.0),
	"ice": Color(0.55, 0.86, 1.0, 0.82),
	"metal": Color(0.72, 0.76, 0.8, 1.0),
	"concrete": Color(0.62, 0.59, 0.53, 1.0),
	"reinforced_concrete": Color(0.48, 0.48, 0.46, 1.0),
}

static func tint_for_surface(surface: String) -> Color:
	return SURFACE_TINTS.get(surface, Color(0.72, 0.68, 0.58, 1.0))

static func is_supported_surface(surface: String) -> bool:
	return SURFACE_TINTS.has(surface)
