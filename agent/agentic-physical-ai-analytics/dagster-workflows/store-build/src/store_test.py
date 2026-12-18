import pyarrow as pa
import pytest
import store


@pytest.mark.usefixtures("experiment_store")
def test_tables_are_written_with_zstd() -> None:
    table = pa.table({"_experiment_id": ["a"], "x": [1.0]})
    store.write_table("canonical", "probe", table)
    store.replace_experiment(
        "canonical",
        "probe",
        table.append_column("y", pa.array([2.0])),
        "a",
    )
    for field in store.open_table("canonical", "probe").schema:
        assert field.metadata[b"lance-encoding:compression"] == b"zstd", field.name
