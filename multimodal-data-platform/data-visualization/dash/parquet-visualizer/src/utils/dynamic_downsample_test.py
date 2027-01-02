import pyarrow as pa
from utils.dynamic_downsample import dynamic_downsample


class TestDynamicDownsample:
    def test_downsamples_large_signal(self) -> None:
        table = pa.table({"_time": range(100), "current": range(100)})

        x, y = dynamic_downsample(table, "_time", "current", max_points=10)

        assert len(x) == 10
        assert y.tolist() == list(range(0, 100, 10))
