import torch
from environment.utils.move_cart_pole import move_cart_pole


class TestMoveCartPole:
    def test_gradient_matches_trying_a_slightly_different_push(self) -> None:
        states = torch.tensor([[0.1, 0.2, 0.3, 0.4]], dtype=torch.float64)
        actions = torch.tensor([[0.5]], dtype=torch.float64, requires_grad=True)
        nudge = 1e-6

        move_cart_pole(states, actions)[0, 2].backward()
        with torch.no_grad():
            difference = move_cart_pole(states, actions + nudge) - move_cart_pole(
                states,
                actions - nudge,
            )

        assert actions.grad is not None
        assert torch.isclose(actions.grad[0, 0], difference[0, 2] / (2 * nudge))
