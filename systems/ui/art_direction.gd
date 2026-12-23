extends RefCounted

## FELLAGUE WORLD visual identity.
## The palette is intentionally restrained: cold polar surfaces carry status,
## warm gold identifies the primary tactical action, and cyan is reserved for
## live/online feedback. Use these helpers for UI so mobile screens stay coherent.

const INK := Color("#080D14")
const INK_BLUE := Color("#0B1A27")
const POLAR_BLUE := Color("#58B8D9")
const GLACIER_CYAN := Color("#8ED9EF")
const SNOW := Color("#EEF7FA")
const GOLD := Color("#F2C14E")
const GOLD_BRIGHT := Color("#FFD66B")
const SIGNAL_GREEN := Color("#58CFA5")
const SIGNAL_RED := Color("#E05A50")
const STEEL := Color("#8DA0AB")

static func panel_style(fill: Color = Color(0.035, 0.065, 0.09, 0.94), border: Color = POLAR_BLUE) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.set_corner_radius_all(18)
	style.set_border_width_all(1)
	style.border_color = border
	style.shadow_color = Color(0.0, 0.02, 0.04, 0.42)
	style.shadow_size = 12
	return style

static func field_style(fill: Color = Color(0.025, 0.07, 0.11, 0.96)) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.set_corner_radius_all(12)
	style.set_border_width_all(1)
	style.border_color = Color(POLAR_BLUE.r, POLAR_BLUE.g, POLAR_BLUE.b, 0.30)
	return style

static func action_style(fill: Color, edge: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.set_corner_radius_all(14)
	style.set_border_width_all(1)
	style.border_width_bottom = 5
	style.border_color = edge
	style.shadow_color = Color(0.0, 0.02, 0.04, 0.30)
	style.shadow_size = 5
	return style
