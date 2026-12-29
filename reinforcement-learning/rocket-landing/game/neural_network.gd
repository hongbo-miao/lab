extends RefCounted
## Runs the trained policy inside Godot, so playing doesn't need Python.

var layers: Array


func _init(path: String) -> void:
	layers = JSON.parse_string(FileAccess.get_file_as_string(path))


func forward(observation: PackedFloat32Array) -> PackedFloat32Array:
	var values := observation
	for layer_index in layers.size():
		var layer: Dictionary = layers[layer_index]
		var outputs := PackedFloat32Array()
		for row_index in layer["weight"].size():
			var row: Array = layer["weight"][row_index]
			var sum: float = layer["bias"][row_index]
			for index in values.size():
				sum += row[index] * values[index]
			outputs.append(sum if layer_index == layers.size() - 1 else tanh(sum))
		values = outputs
	return values
