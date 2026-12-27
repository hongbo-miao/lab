import numpy as np
import pyarrow as pa
from numpy.typing import NDArray

SCHEMA_VERSION: str
SESSIONS_TABLE: str
EPISODES_TABLE: str
SIGNALS_TABLE: str
TIMESERIES_TABLE: str
VIDEO_SEGMENTS_TABLE: str
VIDEO_FRAMES_TABLE: str
LOGS_TABLE: str
POINT_CLOUDS_TABLE: str
BLOB_COLUMNS: list[str]
SOURCE_FORMATS: list[str]
ORIGINS: list[str]
SIGNAL_ROLES: list[str]
LOG_LEVELS: list[str]
POINT_FIELD_TYPES: list[str]

def table_schemas() -> dict[str, pa.Schema]: ...
def decode_encoded_image(data: bytes) -> NDArray[np.uint8]: ...
def raw_image_to_rgb(
    data: bytes,
    width_px: int,
    height_px: int,
    encoding: str,
    row_stride_bytes: int | None = None,
) -> NDArray[np.uint8]: ...
def images_to_model_input(
    images: list[NDArray[np.uint8]],
    resize_shorter_side_px: int,
    crop_size_px: int,
    mean: tuple[float, float, float],
    std: tuple[float, float, float],
) -> NDArray[np.float32]: ...
def pad_to_even(image: NDArray[np.uint8]) -> NDArray[np.uint8]: ...
def build_timeseries_batch(
    session_id: str,
    episode_id: str,
    signal: str,
    relative_time_ns: NDArray[np.int64],
    values: NDArray[np.float64] | list[list[float]],
) -> pa.RecordBatch: ...

class SegmentFrames:
    def __init__(self, clip_start_ns: int) -> None: ...
    def add(self, relative_time_ns: int) -> int: ...
    @property
    def last_time_ns(self) -> int: ...
    @property
    def relative_time_ns(self) -> list[int]: ...
    @property
    def clip_time_us(self) -> list[int]: ...
    def __len__(self) -> int: ...
    def to_video_frames_batch(
        self,
        session_id: str,
        episode_id: str,
        camera: str,
        segment_id: str,
        first_frame_index: int,
    ) -> pa.RecordBatch: ...
