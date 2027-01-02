import logging
import struct
from pathlib import Path

import duckdb
import polars as pl

logger = logging.getLogger(__name__)


def read_messages(filename: Path) -> list[bytes]:
    messages: list[bytes] = []
    with filename.open("rb") as file:
        while size_data := file.read(4):
            if len(size_data) != 4:
                msg = f"Message size is cut off in {filename}"
                raise EOFError(msg)
            size: int = struct.unpack("<I", size_data)[0]
            message = file.read(size)
            if len(message) != size:
                msg = f"Message is cut off in {filename}"
                raise EOFError(msg)
            messages.append(message)
    return messages


def query_motors(
    conn: duckdb.DuckDBPyConnection,
    proto_path: Path,
    messages: list[bytes],
) -> pl.DataFrame:
    conn.execute("select proto_schema_add(?)", [proto_path.read_text()]).fetchall()
    conn.register(
        "messages",
        pl.DataFrame({"data": messages}, schema={"data": pl.Binary}),
    )
    query = """
        select
            proto_get(data, 'production.iot.Motor', 'id') as id,
            proto_get(data, 'production.iot.Motor', 'timestamp_ns')::bigint as timestamp_ns,
            proto_get(data, 'production.iot.Motor', 'temperature1')::double as temperature1,
            proto_get(data, 'production.iot.Motor', 'temperature2')::double as temperature2,
            proto_get(data, 'production.iot.Motor', 'temperature3')::double as temperature3,
            proto_get(data, 'production.iot.Motor', 'temperature4')::double as temperature4,
            proto_get(data, 'production.iot.Motor', 'temperature5')::double as temperature5
        from messages
        order by timestamp_ns
    """
    return conn.sql(query).pl()


def main() -> None:
    messages = read_messages(Path("data/motor_data.pb"))
    with duckdb.connect() as conn:
        conn.install_extension("protoduck", repository="community")
        conn.load_extension("protoduck")
        df = query_motors(
            conn,
            Path("src/protos/production.iot.motor.proto"),
            messages,
        )
        logger.info(df)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main()
