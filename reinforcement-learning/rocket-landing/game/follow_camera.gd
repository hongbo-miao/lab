extends Camera3D
## Keeps both the rocket and the ship in view.

const SHIP_CENTER = Vector3(0.0, 8.0, 0.0)


func follow(rocket: Node3D, delta: float) -> void:
	var weight := 1.0 - exp(-3.0 * delta)
	var height := maxf(rocket.position.y, 11.0)
	var target := Vector3(0.6, 0.0, 1.0).normalized() * (38.0 + height * 0.75)
	target.y = 7.0 + height * 0.35
	position = position.lerp(target, weight)
	look_at(SHIP_CENTER.lerp(rocket.position, 0.5))
