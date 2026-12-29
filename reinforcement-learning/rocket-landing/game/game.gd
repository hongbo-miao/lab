extends Node3D
## Runs the game in one of three modes:
## - Human: the default, one rocket flown with the keyboard
## - Agent: `-- --agent=<path>`, a trained network flies
## - Training: `-- --port=<port>`, Python flies many rockets at once

const Arena = preload("res://arena.gd")
const NeuralNetwork = preload("res://neural_network.gd")
const Rocket = preload("res://rocket.gd")
const TrainerConnection = preload("res://trainer_connection.gd")

const ARENA_SCENE = preload("res://arena.tscn")
const ARENA_SPACING = 1000.0
const TICKS_PER_DECISION = 4
const REPLAY_DELAY_SECONDS = 3.0

var arenas: Array[Arena] = []
var trainer: TrainerConnection
var agent: NeuralNetwork
var tick_count := 0
var episode_count := 0
var landing_count := 0

@onready var camera: Camera3D = $Camera
@onready var status_label: Label = $Interface/Status


func _ready() -> void:
	var arguments := parse_arguments()
	seed(int(arguments.get("seed", "0")))
	if arguments.has("port"):
		trainer = TrainerConnection.new(int(arguments["port"]))
	elif arguments.has("agent"):
		agent = NeuralNetwork.new(arguments["agent"])

	for index in int(arguments.get("arena-count", "1")):
		var arena: Arena = ARENA_SCENE.instantiate()
		arena.position.x = index * ARENA_SPACING
		add_child(arena)
		arena.start_episode()
		arenas.append(arena)


func _physics_process(_delta: float) -> void:
	if tick_count % TICKS_PER_DECISION == 0:
		if trainer:
			exchange_with_trainer()
		else:
			for arena in arenas:
				arena.rocket.set_action(choose_action(arena))
	tick_count += 1

	if not trainer:
		restart_finished_arenas()


func _process(delta: float) -> void:
	if trainer:
		return
	var rocket := arenas[0].rocket
	camera.follow(rocket, delta)
	status_label.text = (
		"Altitude %.0f m\nSpeed %.1f m/s\nFuel %.0f%%\nLanded %d of %d"
		% [
			maxf(arenas[0].get_relative_position().y, 0.0),
			rocket.linear_velocity.length(),
			100.0 * rocket.fuel,
			landing_count,
			episode_count,
		]
	)


## Send what happened since the last action, then wait for the next action.
func exchange_with_trainer() -> void:
	var message := PackedFloat32Array()
	for arena in arenas:
		var reward := arena.take_reward()
		var is_done := arena.is_done()
		var is_landed := arena.is_landed()
		if is_done:
			arena.start_episode()
		message.append_array(arena.get_observation())
		message.append_array([reward, float(is_done), float(is_landed)])
	trainer.send(message)

	var actions := trainer.receive(arenas.size() * Rocket.ACTION_SIZE)
	if actions.is_empty():
		get_tree().quit()
		return
	for index in arenas.size():
		var start := index * Rocket.ACTION_SIZE
		arenas[index].rocket.set_action(actions.slice(start, start + Rocket.ACTION_SIZE))


func choose_action(arena: Arena) -> PackedFloat32Array:
	if agent:
		return agent.forward(arena.get_observation())
	return PackedFloat32Array(
		[
			1.0 if Input.is_key_pressed(KEY_SPACE) else -1.0,
			Input.get_axis("ui_left", "ui_right"),
			Input.get_axis("ui_up", "ui_down"),
		]
	)


func restart_finished_arenas() -> void:
	for arena in arenas:
		if arena.is_done() and arena.seconds_since_done >= REPLAY_DELAY_SECONDS:
			episode_count += 1
			landing_count += int(arena.is_landed())
			print("Landed %d of %d" % [landing_count, episode_count])
			arena.start_episode()


func parse_arguments() -> Dictionary:
	var arguments := {}
	for argument in OS.get_cmdline_user_args():
		var parts := argument.trim_prefix("--").split("=")
		arguments[parts[0]] = parts[1]
	return arguments
