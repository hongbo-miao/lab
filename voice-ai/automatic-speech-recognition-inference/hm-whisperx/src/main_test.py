import importlib
import logging
import sys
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
        monkeypatch.setattr(
            main.threading,
            "Thread",
            lambda target, args, **_: MagicMock(start=lambda: target(*args)),
        )
        audio = np.zeros((10 * main.SAMPLE_RATE, 1), dtype=np.float32)

        processor.audio_callback(audio, len(audio), {}, None)

        assert len(transcribe.call_args.args[0]) == 10 * main.SAMPLE_RATE
        assert len(processor.audio_buffer) == 0.5 * main.SAMPLE_RATE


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
