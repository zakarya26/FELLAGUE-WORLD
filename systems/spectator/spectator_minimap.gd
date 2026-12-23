extends Control
class_name FellagueSpectatorMiniMap

## Small tactical overview containing only server-approved public spectator actors.
var _points: Array[Vector2] = []

func set_public_points(points: Array[Vector2]) -> void:
	_points = points.slice(0, 64)
	queue_redraw()

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.025, 0.07, 0.09, 0.88), true)
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.55, 0.72, 0.78, 0.9), false, 2.0)
	var center := size * 0.5
	draw_line(Vector2(center.x, 5.0), Vector2(center.x, size.y - 5.0), Color(0.3, 0.42, 0.46, 0.5), 1.0)
	draw_line(Vector2(5.0, center.y), Vector2(size.x - 5.0, center.y), Color(0.3, 0.42, 0.46, 0.5), 1.0)
	for point: Vector2 in _points:
		var marker := center + Vector2(point.x * (size.x * 0.43), point.y * (size.y * 0.43))
		draw_circle(marker, 4.0, Color(0.25, 0.9, 0.68, 1.0))
