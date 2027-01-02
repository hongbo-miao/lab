import importlib
import logging
import sys
import threading
from types import ModuleType
from unittest.mock import MagicMock

import numpy as np
import pytest
import torch
import whisperx


@pytest.fixture
def main(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    monkeypatch.setitem(sys.modules, "sounddevice", MagicMock())
    monkeypatch.setattr(whisperx, "load_model", MagicMock())
    monkeypatch.setattr(
        whisperx,
        "load_align_model",
        lambda **_: (MagicMock(), MagicMock()),
    )
    return importlib.import_module("main")


class TestMain:
    def test_processes_full_audio_buffer(
        self,
        main: ModuleType,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        processor = main.WhisperXProcessor(
            "medium.en",
            main.SAMPLE_RATE,
            torch.device("cpu"),
        )
        transcribe = MagicMock()
        monkeypatch.setattr(processor, "_transcribe_with_whisperx", transcribe)
        audio = np.zeros((10 * main.SAMPLE_RATE, 1), dtype=np.float32)

        processor.audio_callback(audio, len(audio), {}, None)
        processor.executor.shutdown()

        assert len(transcribe.call_args.args[0]) == 10 * main.SAMPLE_RATE
        assert len(processor.audio_buffer) == 0.5 * main.SAMPLE_RATE


class TestStartRecording:
    def test_finishes_pending_segments_in_order_on_stop(
        self,
        main: ModuleType,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        processor = main.WhisperXProcessor(
            "medium.en",
            main.SAMPLE_RATE,
            torch.device("cpu"),
        )
        finished = []

        def transcribe(_audio: np.ndarray, segment_num: int) -> None:
            if segment_num == 1:
                threading.Event().wait(0.2)
            finished.append(segment_num)

        monkeypatch.setattr(processor, "_transcribe_with_whisperx", transcribe)
        monkeypatch.setattr(
            main.time,
            "sleep",
            MagicMock(side_effect=KeyboardInterrupt),
        )
        audio = np.zeros((10 * main.SAMPLE_RATE, 1), dtype=np.float32)
        processor.audio_callback(audio, len(audio), {}, None)
        processor.audio_buffer.extend(audio[:, 0])

        processor.start_recording()

        assert finished == [1, 2]


class TestTranscribeWithWhisperx:
    def test_logs_words_without_timestamps(
        self,
        main: ModuleType,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        processor = main.WhisperXProcessor(
            "medium.en",
            main.SAMPLE_RATE,
            torch.device("cpu"),
        )
        words = [{"word": "Hello", "start": 0.12, "end": 0.48}, {"word": "👋"}]
        monkeypatch.setattr(
            whisperx,
            "align",
            lambda *_, **__: {"segments": [{"text": "Hello 👋", "words": words}]},
        )

        with caplog.at_level(logging.INFO):
            processor._transcribe_with_whisperx(np.zeros(1, dtype=np.float32), 1)  # noqa: SLF001

        assert "Words: Hello(0.1-0.5) 👋(?-?)" in caplog.messages
