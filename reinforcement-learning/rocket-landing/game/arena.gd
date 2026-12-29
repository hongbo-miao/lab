extends Node3D
## One ship and one rocket. Decides when an episode ends and what it is worth.

enum Outcome { FLYING, LANDED, CRASHED }

const Rocket = preload("res://rocket.gd")

const ROCKET_SCENE = preload("res://rocket.tscn")
const ROCKET_FOOT_HEIGHT = 11.0  # From the feet to the center of the rocket
const DECK_HALF_WIDTH = 13.0
const HEAVE_HEIGHT = 0.6
const HEAVE_SECONDS = 8.0
const MAX_WIND_FORCE = 4_000.0

const MAX_LANDING_FALL_SPEED = 3.0
const MAX_LANDING_SIDE_SPEED = 1.5
const MAX_LANDING_TILT = deg_to_rad(8.0)

const LANDING_REWARD = 10.0
const CRASH_REWARD = -5.0
const REWARD_PER_SECOND = -0.3

var rocket: Rocket
var outcome := Outcome.FLYING
var seconds_since_done := 0.0
var heave_time := 0.0
var ship_velocity := Vector3.ZERO
var reward := 0.0
var last_score := 0.0

@onready var ship: AnimatableBody3D = $Ship


func _physics_process(delta: float) -> void:
	heave_time += delta
	var phase := TAU * heave_time / HEAVE_SECONDS
	ship.position.y = HEAVE_HEIGHT * sin(phase)
	ship_velocity.y = HEAVE_HEIGHT * cos(phase) * TAU / HEAVE_SECONDS

	if is_done():
		seconds_since_done += delta
		return
	reward += REWARD_PER_SECOND * delta
	var offset := get_relative_position()
	if offset.y < -3.0 or offset.y > 150.0 or Vector2(offset.x, offset.z).length() > 100.0:
		finish(Outcome.CRASHED)


func start_episode() -> void:
	if rocket:
		rocket.queue_free()
	heave_time = randf_range(0.0, HEAVE_SECONDS)
	outcome = Outcome.FLYING
	seconds_since_done = 0.0
	reward = 0.0

	rocket = ROCKET_SCENE.instantiate()
	rocket.position = Vector3(
		randf_range(-25.0, 25.0), randf_range(70.0, 100.0), randf_range(-25.0, 25.0)
	)
	rocket.rotation = Vector3(randf_range(-0.2, 0.2), 0.0, randf_range(-0.2, 0.2))
	rocket.linear_velocity = Vector3(
		randf_range(-5.0, 5.0), randf_range(-20.0, -10.0), randf_range(-5.0, 5.0)
	)
	rocket.wind_force = Vector3.RIGHT.rotated(Vector3.UP, randf_range(0.0, TAU))
	rocket.wind_force *= randf_range(0.0, MAX_WIND_FORCE)
	rocket.touched.connect(_on_rocket_touched)
	add_child(rocket)
	last_score = get_score()


func is_done() -> bool:
	return outcome != Outcome.FLYING


func is_landed() -> bool:
	return outcome == Outcome.LANDED


## Position of the rocket's feet, seen from the middle of the deck.
func get_relative_position() -> Vector3:
	return rocket.position - ship.position - Vector3.UP * ROCKET_FOOT_HEIGHT


func get_relative_velocity() -> Vector3:
	return rocket.linear_velocity - ship_velocity


func get_observation() -> PackedFloat32Array:
	var offset := get_relative_position() / 50.0
	var velocity := get_relative_velocity() / 20.0
	var up := rocket.basis.y
	var spin := rocket.angular_velocity
	var wind := rocket.wind_force / MAX_WIND_FORCE
	return PackedFloat32Array(
		[
			offset.x,
			offset.y,
			offset.z,
			velocity.x,
			velocity.y,
			velocity.z,
			up.x,
			up.y,
			up.z,
			spin.x,
			spin.y,
			spin.z,
			wind.x,
			wind.z,
			rocket.fuel,
		]
	)


## Higher is better: close to the deck, slow and upright.
func get_score() -> float:
	return -(
		get_relative_position().length() / 20.0
		+ get_relative_velocity().length() / 10.0
		+ 2.0 * rocket.basis.y.angle_to(Vector3.UP)
	)


## The reward since the last call: how much the score improved, minus time, plus the ending.
func take_reward() -> float:
	if not is_done():
		var score := get_score()
		reward += score - last_score
		last_score = score
	var taken_reward := reward
	reward = 0.0
	return taken_reward


func finish(new_outcome: Outcome) -> void:
	outcome = new_outcome
	rocket.is_engine_on = false
	reward += LANDING_REWARD if is_landed() else CRASH_REWARD
	if not is_landed():
		rocket.explode()


func _on_rocket_touched(impact_velocity: Vector3) -> void:
	if is_done():
		return
	var velocity := impact_velocity - ship_velocity
	var offset := get_relative_position()
	var is_soft := (
		velocity.y > -MAX_LANDING_FALL_SPEED
		and Vector2(velocity.x, velocity.z).length() < MAX_LANDING_SIDE_SPEED
	)
	var is_upright := rocket.basis.y.angle_to(Vector3.UP) < MAX_LANDING_TILT
	var is_on_deck := maxf(absf(offset.x), absf(offset.z)) < DECK_HALF_WIDTH
	finish(Outcome.LANDED if is_soft and is_upright and is_on_deck else Outcome.CRASHED)
