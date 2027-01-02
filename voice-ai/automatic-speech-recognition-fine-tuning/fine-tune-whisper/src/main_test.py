from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import main
import numpy as np
import pytest
import torch
from datasets import Audio, Dataset
from transformers import (
    BatchEncoding,
    Seq2SeqTrainer,
    WhisperConfig,
    WhisperFeatureExtractor,
    WhisperForConditionalGeneration,
    WhisperProcessor,
    WhisperTokenizer,
)


class TestDataPreparation:
    def test_builds_training_batch(self) -> None:
        tokenizer = MagicMock()
        tokenizer.return_value.input_ids = [7, 8]
        tokenizer.pad.return_value = BatchEncoding(
            {
                "input_ids": torch.tensor([[7, 8, 0]]),
                "attention_mask": torch.tensor([[1, 1, 0]]),
            },
        )
        processor = SimpleNamespace(
            feature_extractor=WhisperFeatureExtractor(),
            tokenizer=tokenizer,
        )
        example = {
            "audio": {"array": np.zeros(16_000), "sampling_rate": 16_000},
            "raw_transcription": "Bonjour",
        }

        features = main.preprocess_function(example, processor)
        batch = main.DataCollator(processor, decoder_start_token_id=1)([features])

        assert tokenizer.call_args.args[0] == "Bonjour"
        assert batch["input_features"].shape == (1, 80, 3000)
        assert batch["labels"].tolist() == [[7, 8, -100]]


class TestMain:
    def test_prepares_training(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        dataset = Dataset.from_dict(
            {
                "audio": [{"array": np.zeros(16_000), "sampling_rate": 16_000}] * 2,
                "raw_transcription": ["Bon"] * 2,
                "gender": ["female"] * 2,
            },
        ).cast_column("audio", Audio(sampling_rate=16_000))
        tokens = [
            "<|endoftext|>",
            "<|startoftranscript|>",
            "<|notimestamps|>",
            "B",
            "o",
            "n",
        ]
        processor = WhisperProcessor(
            WhisperFeatureExtractor(),
            WhisperTokenizer(
                vocab={token: index for index, token in enumerate(tokens)},
                merges=[],
            ),
        )
        model = WhisperForConditionalGeneration(
            WhisperConfig(
                vocab_size=len(tokens),
                d_model=4,
                encoder_layers=1,
                decoder_layers=1,
                encoder_attention_heads=1,
                decoder_attention_heads=1,
                pad_token_id=0,
                bos_token_id=0,
                eos_token_id=0,
                decoder_start_token_id=1,
            ),
        )
        trainers: list[Seq2SeqTrainer] = []

        def load_dataset(_name: str, _config: str, *, split: str) -> Dataset:
            assert split in {"train+validation", "test"}
            return dataset

        def train(trainer: Seq2SeqTrainer) -> None:
            trainers.append(trainer)

        monkeypatch.setattr(main, "load_dataset", load_dataset)
        monkeypatch.setattr(main, "OUTPUT_DIR", str(tmp_path))
        monkeypatch.setattr(main.evaluate, "load", MagicMock())
        monkeypatch.setattr(
            WhisperProcessor,
            "from_pretrained",
            lambda *_args, **_kwargs: processor,
        )
        monkeypatch.setattr(
            WhisperForConditionalGeneration,
            "from_pretrained",
            lambda *_args, **_kwargs: model,
        )
        monkeypatch.setattr(Seq2SeqTrainer, "train", train)

        main.main()

        train_dataset = trainers[0].train_dataset
        assert train_dataset.column_names == ["input_features", "labels"]
        assert (
            processor.tokenizer.decode(train_dataset[0]["labels"])
            == "<|startoftranscript|><|notimestamps|>Bon<|endoftext|>"
        )
