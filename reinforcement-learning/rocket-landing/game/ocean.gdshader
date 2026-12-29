shader_type spatial;

varying vec2 surface_position;

float wave(vec2 point, vec2 direction, float length, float speed) {
	return sin(dot(point, normalize(direction)) * TAU / length + TIME * speed);
}

float get_height(vec2 point) {
	return 0.35 * wave(point, vec2(1.0, 0.4), 31.0, 0.9)
			+ 0.2 * wave(point, vec2(-0.6, 1.0), 17.0, 1.3)
			+ 0.08 * wave(point, vec2(0.3, -1.0), 7.3, 2.1)
			+ 0.05 * wave(point, vec2(1.0, 1.0), 4.1, 2.9);
}

void vertex() {
	surface_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	float step_size = 0.2;
	float height = get_height(surface_position);
	vec3 normal = normalize(vec3(
			height - get_height(surface_position + vec2(step_size, 0.0)),
			step_size,
			height - get_height(surface_position + vec2(0.0, step_size))));
	NORMAL = normalize((VIEW_MATRIX * vec4(normal, 0.0)).xyz);
	ALBEDO = vec3(0.01, 0.06, 0.1);
	ROUGHNESS = 0.15;
	METALLIC = 0.3;
}
