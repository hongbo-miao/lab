import io
import os
from dataclasses import dataclass
from fractions import Fraction
from typing import Final

import av
import numpy as np
from av.video.frame import PictureType
from av.video.stream import VideoStream

from recording_lance._core import SegmentFrames, pad_to_even

MICROSECONDS_PER_SECOND: Final = 1_000_000
TIME_BASE: Final = Fraction(1, MICROSECONDS_PER_SECOND)

# One codec for every source, so every clip decodes the same way and costs the same to seek: AV1,
# the smallest files at a given quality, royalty-free, and LeRobot's default
CODEC: Final = "av1"
# The AV1 encoder and its options. SVT-AV1 runs on CPUs; quality 30 (lower is better) keeps fine
# detail at a fraction of the source size. NVENC runs on NVIDIA GPUs that have an AV1 encoder, and
# forced-idr makes the keyframes this module asks for real keyframes.
ENCODER_OPTIONS: Final = {
    "libsvtav1": {"crf": "30"},
    "av1_nvenc": {"rc": "vbr", "cq": "30", "preset": "p5", "forced-idr": "1"},
}
DEFAULT_ENCODER: Final = "libsvtav1"


def video_encoder() -> str:
    """Return the AV1 encoder: RECORDING_LANCE_VIDEO_ENCODER, or SVT-AV1."""
    encoder = os.environ.get("RECORDING_LANCE_VIDEO_ENCODER", DEFAULT_ENCODER)
    if encoder not in ENCODER_OPTIONS:
        msg = f"RECORDING_LANCE_VIDEO_ENCODER must be one of {sorted(ENCODER_OPTIONS)}, got {encoder!r}"
        raise ValueError(msg)
    return encoder


# A keyframe at least every second, by timestamp, so any frame decodes from at most 1 s of video
KEYFRAME_INTERVAL_NS: Final = 1_000_000_000
# Each clip holds up to 10 s, a few MB, so reading one frame fetches one small blob
SEGMENT_DURATION_NS: Final = 10_000_000_000
# Keyframes are forced by timestamp, so the encoder's own frame-count interval only needs to be
# longer than any real one
ENCODER_GOP_SIZE: Final = 1_000


@dataclass(frozen=True)
class EncodedSegment:
    clip: bytes
    codec: str
    width_px: int
    height_px: int
    # When the clip starts in the episode, and the time from its first frame to its last
    relative_time_ns: int
    duration_ns: int
    # Frame times, kept in Rust
    frames: SegmentFrames


def _pad_to_even(image: np.ndarray) -> np.ndarray:
    if image.shape[0] % 2 == 0 and image.shape[1] % 2 == 0:
        return image
    return pad_to_even(image)


class SegmentEncoder:
    """Encode RGB frames into one MP4 clip that starts on a keyframe."""

    def __init__(
        self,
        width_px: int,
        height_px: int,
        clip_start_ns: int,
        threads: int | None = None,
    ) -> None:
        self.width_px = width_px
        self.height_px = height_px
        self.clip_start_ns = clip_start_ns
        self._buffer = io.BytesIO()
        self._container = av.open(self._buffer, mode="w", format="mp4")
        encoder = video_encoder()
        stream = self._container.add_stream(encoder)
        if not isinstance(stream, VideoStream):
            msg = f"Encoder {encoder} did not create a video stream"
            raise TypeError(msg)
        codec_context = stream.codec_context
        codec_context.width = width_px + width_px % 2
        codec_context.height = height_px + height_px % 2
        codec_context.pix_fmt = "yuv420p"
        codec_context.time_base = TIME_BASE
        codec_context.gop_size = ENCODER_GOP_SIZE
        options = dict(ENCODER_OPTIONS[encoder])
        if threads is not None and encoder == "libsvtav1":
            # SVT-AV1 ignores FFmpeg's thread count and otherwise uses every core
            options["svtav1-params"] = f"lp={threads}"
        codec_context.options = options
        stream.time_base = TIME_BASE
        self._stream = stream
        self._frames = SegmentFrames(clip_start_ns)
        self._last_keyframe_ns: int | None = None

    @property
    def frame_count(self) -> int:
        return len(self._frames)

    def add_frame(self, relative_time_ns: int, image: np.ndarray) -> None:
        frame = av.VideoFrame.from_ndarray(_pad_to_even(image), format="rgb24")
        # MP4 needs strictly increasing timestamps, so duplicates are nudged forward by 1 microsecond
        frame.pts = self._frames.add(relative_time_ns)
        frame.time_base = TIME_BASE
        if (
            self._last_keyframe_ns is None
            or relative_time_ns - self._last_keyframe_ns >= KEYFRAME_INTERVAL_NS
        ):
            frame.pict_type = PictureType.I
            self._last_keyframe_ns = relative_time_ns
        self._mux(self._stream.encode(frame))

    def _mux(self, packets: list[av.Packet]) -> None:
        for packet in packets:
            self._container.mux(packet)

    def finish(self) -> EncodedSegment:
        self._mux(self._stream.encode(None))
        self._container.close()
        return EncodedSegment(
            clip=self._buffer.getvalue(),
            codec=CODEC,
            width_px=self.width_px,
            height_px=self.height_px,
            relative_time_ns=self.clip_start_ns,
            duration_ns=self._frames.last_time_ns - self.clip_start_ns,
            frames=self._frames,
        )


class SegmentedVideoEncoder:
    """Split a stream of RGB frames into MP4 clips of up to 10 s."""

    def __init__(self, threads: int | None = None) -> None:
        """Threads caps the encoder's threads, e.g. to the CPUs a task was given; None uses every core."""
        self._threads = threads
        self._current: SegmentEncoder | None = None

    def add_frame(
        self,
        relative_time_ns: int,
        image: np.ndarray,
    ) -> EncodedSegment | None:
        """Add a frame. Returns the previous clip when this frame starts a new one."""
        if image.ndim != 3 or image.shape[2] != 3 or image.dtype != np.uint8:
            msg = f"Expected an RGB uint8 image of shape (height_px, width_px, 3), got {image.shape} {image.dtype}"
            raise ValueError(msg)
        height_px, width_px = image.shape[:2]
        finished: EncodedSegment | None = None
        current = self._current
        if current is not None and (
            relative_time_ns - current.clip_start_ns >= SEGMENT_DURATION_NS
            or (width_px, height_px) != (current.width_px, current.height_px)
        ):
            finished = current.finish()
            current = None
        if current is None:
            current = SegmentEncoder(
                width_px,
                height_px,
                relative_time_ns,
                self._threads,
            )
            self._current = current
        current.add_frame(relative_time_ns, image)
        return finished

    def finish(self) -> EncodedSegment | None:
        if self._current is None or self._current.frame_count == 0:
            return None
        segment = self._current.finish()
        self._current = None
        return segment
