from count_cycles import count_cycles


class TestCountCycles:
    def test_standard_example(self) -> None:
        # The example of ASTM E1049, figure 6
        cycles = count_cycles([-2, 1, -3, 5, -1, 3, -4, 4, -2])

        assert sorted(cycles) == [
            (3, 0.5),
            (4, 0.5),
            (4, 1.0),
            (6, 0.5),
            (8, 0.5),
            (8, 0.5),
            (9, 0.5),
        ]
