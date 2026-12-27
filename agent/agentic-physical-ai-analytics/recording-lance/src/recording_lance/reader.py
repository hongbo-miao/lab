from pathlib import Path

import lance
import pyarrow as pa
import pyarrow.compute as pc

from recording_lance.schemas import BLOB_COLUMNS, TABLE_SCHEMAS, VIDEO_SEGMENTS_TABLE


def table_uri(output_dir: Path | str, table: str) -> str:
    """Where a table lives: a local folder or an object store URI such as s3://bucket/recording."""
    return f"{str(output_dir).rstrip('/')}/{table}.lance"


def open_table(
    output_dir: Path | str,
    table: str,
    storage_options: dict[str, str] | None = None,
) -> lance.LanceDataset:
    return lance.dataset(table_uri(output_dir, table), storage_options=storage_options)


def open_existing_table(
    output_dir: Path | str,
    table: str,
    storage_options: dict[str, str] | None = None,
) -> lance.LanceDataset | None:
    """Open a table, or return None when it was never written."""
    try:
        return open_table(output_dir, table, storage_options)
    except ValueError:
        # Lance reports a missing dataset as a ValueError
        return None


def read_table(
    output_dir: Path | str,
    table: str,
    columns: list[str] | None = None,
    storage_options: dict[str, str] | None = None,
) -> pa.Table:
    return open_table(output_dir, table, storage_options).to_table(columns=columns)


def read_clip(
    output_dir: Path | str,
    segment_id: str,
    storage_options: dict[str, str] | None = None,
) -> bytes:
    """Read one video segment's MP4 bytes from the blob column."""
    dataset = open_table(output_dir, VIDEO_SEGMENTS_TABLE, storage_options)
    matches = dataset.to_table(
        columns=["_segment_id"],
        filter=pc.field("_segment_id") == segment_id,
        with_row_id=True,
    )
    if matches.num_rows != 1:
        msg = f"Expected one segment {segment_id!r}, found {matches.num_rows}"
        raise KeyError(msg)
    row_id = matches.column("_rowid")[0].as_py()
    blob = dataset.take_blobs("_clip", ids=[row_id])[0]
    if blob is None:
        msg = f"Segment {segment_id!r} has no clip"
        raise KeyError(msg)
    with blob:
        return blob.read()


def validate_tables(output_dir: Path | str) -> None:
    """Check that every table exists and matches the shared schema."""
    for table, expected in TABLE_SCHEMAS.items():
        actual = open_table(output_dir, table).schema
        if actual.names != expected.names:
            msg = f"Table {table} has columns {actual.names}, expected {expected.names}"
            raise ValueError(msg)
        for expected_field in expected:
            actual_type = actual.field(expected_field.name).type
            # Lance reports blob columns as its own extension type
            if (
                expected_field.name not in BLOB_COLUMNS
                and actual_type != expected_field.type
            ):
                msg = f"Table {table} column {expected_field.name} is {actual_type}, expected {expected_field.type}"
                raise ValueError(msg)
