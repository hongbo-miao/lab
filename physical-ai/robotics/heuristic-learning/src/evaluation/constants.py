import math

from world.types.conditions import Conditions

PRACTICE = Conditions()
# Fixed before the first program was written, and not used while learning
UNSEEN_CONDITIONS = {
    "New places": Conditions(min_direction_rad=0.8, max_direction_rad=2.4),
    "Noisy camera": Conditions(
        position_noise_m=0.01,
        angle_noise_rad=math.radians(5),
    ),
    "Late camera": Conditions(camera_delay_steps=2),
    "Slippery table": Conditions(table_friction=0.1),
    "Bigger, heavier box": Conditions(
        box_length_m=0.16,
        box_width_m=0.08,
        box_mass_kg=0.5,
    ),
    "Longer forearm": Conditions(forearm_length_m=0.35),
}
PRACTICE_SEED = 1
PRACTICE_EPISODE_COUNT = 200
TEST_SEED = 1000
TEST_EPISODE_COUNT = 500
