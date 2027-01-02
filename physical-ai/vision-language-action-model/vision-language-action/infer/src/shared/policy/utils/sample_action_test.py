import torch
from shared.policy.utils.sample_action import sample_action
from vision_language_action_lib.policy.models.flow_matching_policy import (
    FlowMatchingPolicy,
)
from vision_language_action_lib.policy.utils.clamp_action import (
    ACTION_MAXIMUM,
    ACTION_MINIMUM,
)


class TestSampleAction:
    def test_samples_bounded_repeatable_action(self) -> None:
        policy = FlowMatchingPolicy(
            context_dimension=8,
            action_dimension=6,
            hidden_dimension=16,
            layer_count=2,
        )
        context = torch.rand(1, 8)

        action = sample_action(policy, context, num_integration_steps=2, seed=0)

        assert all(
            minimum <= value <= maximum
            for minimum, value, maximum in zip(
                ACTION_MINIMUM,
                action.model_dump().values(),
                ACTION_MAXIMUM,
                strict=True,
            )
        )
        assert action == sample_action(
            policy,
            context,
            num_integration_steps=2,
            seed=0,
        )
