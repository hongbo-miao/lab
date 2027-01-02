import shutil
from pathlib import Path

import pandas as pd
from driver_features.example import (
    driver,
    driver_hourly_stats_view,
    driver_stats_fs,
)
from feast import FeatureStore


class TestSmoke:
    def test_feature_service_exposes_driver_stats(self) -> None:
        [projection] = driver_stats_fs.feature_view_projections

        assert projection.name == "driver_hourly_stats"
        assert [feature.name for feature in projection.features] == [
            "conv_rate",
            "acc_rate",
            "avg_daily_trips",
        ]

    def test_historical_features_return_driver_stats(self, tmp_path: Path) -> None:
        shutil.copy("driver_features/feature_store.yaml", tmp_path)
        data_path = tmp_path / "data"
        data_path.mkdir()
        event_timestamp = pd.Timestamp("2026-01-01T12:00:00Z")
        pd.DataFrame(
            {
                "driver_id": [1001],
                "event_timestamp": [event_timestamp],
                "created": [event_timestamp],
                "conv_rate": [0.5],
                "acc_rate": [0.25],
                "avg_daily_trips": [100],
            },
        ).astype({"conv_rate": "float32", "acc_rate": "float32"}).to_parquet(
            data_path / "driver_stats.parquet",
        )
        store = FeatureStore(repo_path=str(tmp_path))
        store.apply([driver, driver_hourly_stats_view, driver_stats_fs])

        features = store.get_historical_features(
            entity_df=pd.DataFrame(
                {"driver_id": [1001], "event_timestamp": [event_timestamp]},
            ),
            features=driver_stats_fs,
        ).to_df()

        assert features["conv_rate"].tolist() == [0.5]
        assert features["acc_rate"].tolist() == [0.25]
        assert features["avg_daily_trips"].tolist() == [100]
