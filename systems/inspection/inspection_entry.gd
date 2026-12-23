class_name InspectionEntry
extends Resource

## Data-only definition for a discoverable world entry.
enum EntryType { DOCUMENT, MODEL_3D, AUDIO, CINEMATIC }

@export var entry_id: StringName = &""
@export var title: String = ""
@export_multiline var description: String = ""
@export var entry_type: EntryType = EntryType.DOCUMENT
@export_multiline var document_text: String = ""
@export var preview_scene: PackedScene
@export var audio_stream: AudioStream
@export var thumbnail: Texture2D

func is_valid_entry() -> bool:
	return not String(entry_id).strip_edges().is_empty() and not title.strip_edges().is_empty()
