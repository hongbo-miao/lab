import pytest
from demonstration.types.start_corner import StartCorner
from demonstration.utils.plan_fold import plan_fold
from evaluation.utils.score_fold import score_fold
from simulation.towel_simulation import TowelSimulation
from simulation.types.towel_placement import TowelPlacement


class TestPlanFold:
    @pytest.mark.parametrize("start_corner", list(StartCorner))
    def test_folds_a_turned_towel(self, start_corner: StartCorner) -> None:
        simulation = TowelSimulation(
            TowelPlacement(offset_x_m=0.03, offset_y_m=-0.02, yaw_rad=0.2),
        )

        for command in plan_fold(simulation.get_towel_vertices(), start_corner):
            simulation.step(command)

        assert score_fold(simulation.get_towel_vertices()).is_folded
