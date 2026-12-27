import numpy as np
import pytest

from recording_lance.video import DEFAULT_ENCODER, SegmentedVideoEncoder, video_encoder


def test_encoder_defaults_to_svt_av1(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RECORDING_LANCE_VIDEO_ENCODER", raising=False)
    assert video_encoder() == DEFAULT_ENCODER == "libsvtav1"


def test_encoder_can_be_nvenc(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RECORDING_LANCE_VIDEO_ENCODER", "av1_nvenc")
    assert video_encoder() == "av1_nvenc"


def test_unknown_encoder_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RECORDING_LANCE_VIDEO_ENCODER", "libx264")
    with pytest.raises(ValueError, match="RECORDING_LANCE_VIDEO_ENCODER"):
        video_encoder()


def test_encoder_threads_cap_svt_av1(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RECORDING_LANCE_VIDEO_ENCODER", raising=False)
    encoder = SegmentedVideoEncoder(threads=1)
    for index in range(3):
        encoder.add_frame(index * 33_333_333, np.zeros((48, 64, 3), dtype=np.uint8))
    segment = encoder.finish()
    assert segment is not None
    assert segment.duration_ns == 66_666_666
