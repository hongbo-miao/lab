CUBE_COLORS = {
    "red": "0.85 0.12 0.12 1",
    "green": "0.15 0.7 0.2 1",
    "blue": "0.15 0.3 0.85 1",
}
CUBE_HALF_SIZE_M = 0.02
PLATE_RADIUS_M = 0.07
PLATE_HALF_HEIGHT_M = 0.005
MAX_FINGER_OPENING_M = 0.04  # per finger

HOME_POSITION = (0.45, 0.0, 0.26)
HAND_JOINTS = ("hand_x", "hand_y", "hand_z", "hand_yaw")
FINGER_JOINTS = ("finger_left", "finger_right")

CONTROL_STEP_S = 0.05
PHYSICS_STEP_S = 0.002
PHYSICS_STEPS_PER_CONTROL_STEP = round(CONTROL_STEP_S / PHYSICS_STEP_S)
MAX_STEPS_PER_GOAL = 300

OBJECTS = (*(f"{color} cube" for color in CUBE_COLORS), "plate")

# A camera that looks straight down on the table, used when the model does its own 3D math
CAMERA_X_M = 0.6
CAMERA_Y_M = 0.0
CAMERA_HEIGHT_M = 1.0
CAMERA_FOCAL_PX = 600
CAMERA_CENTER_PX = 320
