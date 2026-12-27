import numpy as np
from demonstration.types.demonstration import Demonstration
from demonstration.types.start_corner import StartCorner
from demonstration.utils.plan_fold import plan_fold
from evaluation.utils.score_fold import score_fold
from simulation.towel_simulation import TowelSimulation
from simulation.types.towel_placement import TowelPlacement


def record_demonstration(seed: int) -> Demonstration | None:
    """Fold one towel with the script. Return nothing if the fold failed."""
    random_generator = np.random.default_rng(seed)
    simulation = TowelSimulation(TowelPlacement.sample(random_generator))
    # Like two people with different habits, half of the folds start from the other corner
    start_corner = random_generator.choice(list(StartCorner))
    commands = plan_fold(simulation.get_towel_vertices(), start_corner)
    observations = []
    for command in commands:
        observations.append(simulation.observe())
        simulation.step(command)
    simulation.close()
    if not score_fold(simulation.get_towel_vertices()).is_folded:
        return None
    return Demonstration(
        images=np.stack([observation.image for observation in observations]),
        gripper_states=np.stack(
            [observation.gripper_state for observation in observations],
        ),
        commands=commands.astype(np.float32),
    )
