import daft
from config import TRINO_URL


# Function to get event IDs from Trino based on data source
def get_event_ids(data_source: str) -> list[str]:
    sql_query: str = f"""
    select name
    from postgresql.public.{data_source}_events
    """  # noqa: S608
    event_df = daft.read_sql(sql_query, TRINO_URL)
    return event_df.to_arrow()["name"].to_pylist()
