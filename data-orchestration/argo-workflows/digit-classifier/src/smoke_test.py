import json
from pathlib import Path

import prepare_data
import train_best
import try_gamma


class TestSmoke:
    def test_pipeline(self, tmp_path: Path) -> None:
        digits_path = tmp_path / "digits.npz"
        result_path = tmp_path / "result.json"
        model_path = tmp_path / "model.joblib"
        accuracy_path = tmp_path / "accuracy.txt"

        prepare_data.main(digits_path)
        results = []
        for gamma in (0.001, 0.1):
            try_gamma.main(digits_path, gamma, result_path)
            results.append(json.loads(result_path.read_text()))
        train_best.main(digits_path, results, model_path, accuracy_path)

        assert results[0]["accuracy"] > results[1]["accuracy"]
        assert float(accuracy_path.read_text()) > 0.95
        assert model_path.exists()
