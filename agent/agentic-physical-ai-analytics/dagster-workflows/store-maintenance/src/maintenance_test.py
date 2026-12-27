import hashlib
import json
from pathlib import Path

import dagster as dg
import lance
import pyarrow as pa
import pytest
from maintenance import keep_finding_versions, maintain_tables, unused_raw

BUILT_ID = "01a286ac-5d92-7220-ac43-f87e29e9c145"
BUILDING_ID = "01a286ac-5d92-7220-ac43-f87d930c94f9"


@pytest.fixture
def store_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("STORE_URI", str(tmp_path))
    return tmp_path


def write_raw(root: Path, raw_key: str, experiment_id: str) -> None:
    """Raw data and its index entry, as store-build's raw/files asset writes them."""
    (root / "raw" / raw_key).mkdir(parents=True)
    (root / "raw" / raw_key / "data.bin").write_bytes(b"raw")
    index = root / "raw" / "_index"
    index.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(raw_key.encode()).hexdigest()[:32]
    (index / f"{digest}.json").write_text(
        json.dumps({"raw_key": raw_key, "experiment_id": experiment_id}),
    )


def write_experiments(root: Path, raw_keys: list[str] | None) -> None:
    rows: dict[str, list] = {"_experiment_id": [BUILT_ID]}
    if raw_keys is not None:
        rows["raw_keys"] = [raw_keys]
    lance.write_dataset(
        pa.table(rows),
        str(root / "canonical" / "experiments.lance"),
        mode="overwrite",
    )


class TestUnusedRaw:
    def test_finds_raw_data_a_built_experiment_no_longer_reads(
        self,
        store_root: Path,
    ) -> None:
        write_raw(store_root, "huggingface/robot/v1", BUILT_ID)
        write_raw(store_root, "huggingface/robot/v2", BUILT_ID)
        # Fetched by an experiment whose build has not written canonical rows yet
        write_raw(store_root, "huggingface/drone/v1", BUILDING_ID)
        write_experiments(store_root, ["huggingface/robot/v2"])
        context = dg.build_op_context()

        assert unused_raw(context, delete=False) == ["huggingface/robot/v1"]
        assert (store_root / "raw" / "huggingface/robot/v1").exists()

        assert unused_raw(context, delete=True) == ["huggingface/robot/v1"]
        assert not (store_root / "raw" / "huggingface/robot/v1").exists()
        assert (store_root / "raw" / "huggingface/robot/v2").exists()
        assert (store_root / "raw" / "huggingface/drone/v1").exists()
        assert unused_raw(context, delete=False) == []

    def test_skips_a_store_that_does_not_record_raw_keys(
        self,
        store_root: Path,
    ) -> None:
        write_raw(store_root, "huggingface/robot/v1", BUILT_ID)
        context = dg.build_op_context()
        assert unused_raw(context, delete=True) == []
        write_experiments(store_root, None)
        assert unused_raw(context, delete=True) == []
        assert (store_root / "raw" / "huggingface/robot/v1").exists()


class TestMaintainTables:
    def test_compacts_every_table_found_and_removes_old_versions(
        self,
        store_root: Path,
    ) -> None:
        uri = str(store_root / "derived" / "pairs.lance")
        lance.write_dataset(pa.table({"_experiment_id": [BUILT_ID]}), uri)
        for _ in range(3):
            lance.write_dataset(
                pa.table({"_experiment_id": [BUILT_ID]}),
                uri,
                mode="append",
            )
        lance.dataset(uri).create_scalar_index("_experiment_id", "BTREE")
        assert len(lance.dataset(uri).get_fragments()) == 4

        maintain_tables(dg.build_op_context(), keep_days=0)

        dataset = lance.dataset(uri)
        assert len(dataset.get_fragments()) == 1
        assert len(dataset.versions()) == 1
        assert dataset.count_rows() == 4


class TestKeepFindingVersions:
    def test_tagged_versions_survive_cleanup(self, store_root: Path) -> None:
        uri = str(store_root / "derived" / "pairs.lance")
        lance.write_dataset(pa.table({"_experiment_id": [BUILT_ID]}), uri)
        for _ in range(3):
            lance.write_dataset(
                pa.table({"_experiment_id": [BUILT_ID]}),
                uri,
                mode="overwrite",
            )
        findings = [
            {"finding_id": "a", "table_versions": json.dumps({"derived/pairs": 2})},
            {"finding_id": "b", "table_versions": json.dumps({"derived/pairs": 2})},
            # Cites a version that no longer exists and a table that never did
            {
                "finding_id": "c",
                "table_versions": json.dumps({"derived/pairs": 99, "derived/nope": 1}),
            },
            {"finding_id": "d", "table_versions": None},
        ]
        lance.write_dataset(
            pa.Table.from_pylist(findings),
            str(store_root / "derived" / "findings.lance"),
        )
        context = dg.build_op_context()

        assert keep_finding_versions(context) == 1
        assert keep_finding_versions(context) == 0
        maintain_tables(context, keep_days=0)

        versions = [v["version"] for v in lance.dataset(uri).versions()]
        assert 2 in versions
        assert lance.dataset(uri, version=2).count_rows() == 1
        assert lance.dataset(uri).tags.list()["finding-v2"]["version"] == 2
