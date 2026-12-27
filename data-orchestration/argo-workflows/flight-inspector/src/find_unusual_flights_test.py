from pathlib import Path

import find_unusual_flights


class TestMain:
    def test_find_hard_landing(self, tmp_path: Path) -> None:
        rows = [
            f"1,{flight},100,{80 + flight % 7},{1e9 + flight * 1e6}"
            for flight in range(49)
        ]
        (tmp_path / "1.csv").write_text(
            "\n".join(
                [
                    "aircraft,flight,cycle_count,maximum_range,damage",
                    *rows,
                    "1,49,100,170,9e9",
                ],
            ),
        )
        chart_path = tmp_path / "chart.png"

        names = find_unusual_flights.main(tmp_path, chart_path, 1)

        assert names == ["aircraft 1, flight 49"]
        assert chart_path.exists()
