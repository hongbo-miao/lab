LINK_LENGTH_M = 0.4
ARM_HEIGHT_M = 0.16
LINK_MASSES_KG = (1.0, 0.6, 0.15)
# How much the turning motors resist a change of speed: shoulder, elbow, wrist
ARMATURES = (0.02, 0.02, 0.005)
PUCK_RADIUS_M = 0.035
PUCK_HEIGHT_M = 0.025
PUCK_CENTER_HEIGHT_M = PUCK_HEIGHT_M / 2 + 0.001
# The puck stands on four small feet, because simulators disagree about large flat contacts
FOOT_RADIUS_M = 0.004
FOOT_DISTANCE_M = 0.018
FOOT_HEIGHT_M = FOOT_RADIUS_M - PUCK_CENTER_HEIGHT_M
TARGET_RADIUS_M = 0.05
COMMANDS_PER_SECOND = 25
