from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from services import load_data as load_data_module
from services.load_data import load_data


class TestLoadData:
    def test_reads_again_after_failure(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(load_data_module, "S3_BROWSER_URL", str(tmp_path))
        with pytest.raises(FileNotFoundError):
            load_data("motor", "event-1")

        (tmp_path / "motor_parquet").mkdir()
        pq.write_table(
            pa.table({"_time": [1], "motor_current": [2.0]}),
            tmp_path / "motor_parquet" / "event-1.parquet",
        )

        assert load_data("motor", "event-1") == (None, ["_time", "motor_current"])
