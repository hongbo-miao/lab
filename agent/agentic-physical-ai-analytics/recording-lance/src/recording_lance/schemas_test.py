import lance
import pyarrow as pa

from recording_lance.schemas import (
    TABLE_SCHEMAS,
    TIMESERIES_SCHEMA,
    VIDEO_SEGMENTS_SCHEMA,
)


def test_clip_column_is_the_lance_blob_field() -> None:
    assert VIDEO_SEGMENTS_SCHEMA.field("_clip") == lance.blob_field(
        "_clip",
        nullable=False,
    )


def test_schemas_come_from_rust_for_every_table() -> None:
    assert set(TABLE_SCHEMAS) == {
        "sessions",
        "episodes",
        "signals",
        "timeseries",
        "video_segments",
        "video_frames",
        "logs",
        "point_clouds",
    }
    assert TIMESERIES_SCHEMA.field("values").type == pa.list_(pa.float64())
    assert not TIMESERIES_SCHEMA.field("_relative_time_ns").nullable
