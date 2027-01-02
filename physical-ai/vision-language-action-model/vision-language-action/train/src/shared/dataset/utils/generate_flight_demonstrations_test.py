import torch
from shared.dataset.utils.generate_flight_demonstrations import (
    demonstrations_to_tensors,
    generate_flight_demonstrations,
    generate_landing_demonstration,
    generate_takeoff_demonstration,
)
from vision_language_action_lib.policy.utils.clamp_action import clamp_action


class TestGenerateFlightDemonstrations:
    def test_landing_descends_and_takeoff_climbs(self) -> None:
        images, instructions, actions = demonstrations_to_tensors(
            [generate_landing_demonstration(), generate_takeoff_demonstration()],
            torch.device("cpu"),
        )

        assert images[0].size == (256, 256)
        assert len(instructions) == 2
        assert actions[0, 2] < 0 < actions[1, 2]

    def test_demonstrations_stay_within_action_limits(self) -> None:
        _, _, actions = demonstrations_to_tensors(
            generate_flight_demonstrations(sample_count=200),
            torch.device("cpu"),
        )

        assert torch.equal(clamp_action(actions), actions)
