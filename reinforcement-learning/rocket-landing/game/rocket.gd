extends RigidBody3D
## A rocket booster with one engine that can throttle and tilt.

signal touched(impact_velocity: Vector3)

const ACTION_SIZE = 3
const MAX_THRUST = 200_000.0  # About twice the weight
const MAX_GIMBAL_ANGLE = deg_to_rad(8.0)
const ENGINE_OFFSET = Vector3(0.0, -10.0, 0.0)
const BURN_SECONDS = 9.0  # At full throttle

var throttle := 0.0
var gimbal := Vector2.ZERO
var wind_force := Vector3.ZERO
var fuel := 1.0
var is_engine_on := true
var velocity_before_contact := Vector3.ZERO

@onready var flame: Node3D = $Flame


func _ready() -> void:
	body_entered.connect(func(_body: Node) -> void: touched.emit(velocity_before_contact))


func _physics_process(delta: float) -> void:
	velocity_before_contact = linear_velocity
	var power := throttle if is_engine_on and fuel > 0.0 else 0.0
	fuel = maxf(fuel - power * delta / BURN_SECONDS, 0.0)

	# Tilting the engine pushes the tail sideways, which turns the rocket
	var engine_rotation := Basis.from_euler(Vector3(gimbal.y, 0.0, -gimbal.x) * MAX_GIMBAL_ANGLE)
	var thrust := basis * engine_rotation * Vector3.UP * power * MAX_THRUST
	apply_force(thrust, basis * ENGINE_OFFSET)
	apply_central_force(wind_force)

	flame.visible = power > 0.01
	flame.basis = engine_rotation.scaled_local(
		Vector3(1.0, 0.3 + power * randf_range(0.8, 1.0), 1.0)
	)


## Each value is between -1 and 1: throttle, tilt along x, tilt along z.
func set_action(action: PackedFloat32Array) -> void:
	throttle = (clampf(action[0], -1.0, 1.0) + 1.0) / 2.0
	gimbal = Vector2(clampf(action[1], -1.0, 1.0), clampf(action[2], -1.0, 1.0))


func explode() -> void:
	freeze = true
	$Model.hide()
	flame.hide()
	$Explosion.restart()
