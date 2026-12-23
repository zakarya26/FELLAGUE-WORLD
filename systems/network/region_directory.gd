extends RefCounted
class_name RegionDirectory

const CONFIG_PATH := "res://server/region_endpoints.json"
static func all_regions() -> Array:
	if not FileAccess.file_exists(CONFIG_PATH):
		return []
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(CONFIG_PATH))
	if not parsed is Dictionary:
		return []
	var raw_regions: Variant = parsed.get("regions", [])
	if not raw_regions is Array:
		return []
	var result: Array = []
	var seen: Dictionary = {}
	for entry: Variant in raw_regions:
		if not entry is Dictionary or not bool(entry.get("enabled", true)):
			continue
		var region_id := str(entry.get("id", "")).strip_edges()
		if region_id.is_empty() or seen.has(region_id):
			continue
		seen[region_id] = true
		result.append(entry.duplicate(true))
	return result

static func default_region_id() -> String:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(CONFIG_PATH)) if FileAccess.file_exists(CONFIG_PATH) else null
	if parsed is Dictionary:
		var preferred := str(parsed.get("default_region", "")).strip_edges()
		if not preferred.is_empty() and not get_region(preferred).is_empty():
			return preferred
	var regions := all_regions()
	return str(regions[0].get("id", "")) if not regions.is_empty() else ""

static func get_region(region_id: String) -> Dictionary:
	for entry: Variant in all_regions():
		if str(entry.get("id", "")) == region_id:
			return entry
	return {}

