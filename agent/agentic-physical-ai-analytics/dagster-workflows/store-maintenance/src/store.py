"""
The store as upkeep sees it: every Lance table in each layer, found by listing, and its filesystem.

Upkeep does not know which tables store-build writes; it maintains whatever tables are there.
"""

import os

import lance
from pyarrow import fs

# STORE_URI is s3://agentic-physical-ai-analytics in the cluster; tests point it at a local folder
DEFAULT_STORE_URI = "s3://agentic-physical-ai-analytics"
# Layer folders that hold Lance tables
TABLE_LAYERS = ("canonical", "derived")


def store_uri() -> str:
    return os.environ.get("STORE_URI", DEFAULT_STORE_URI).rstrip("/")


def is_object_store() -> bool:
    return store_uri().startswith("s3://")


def storage_options() -> dict[str, str]:
    if not is_object_store():
        return {}
    endpoint = os.environ["AWS_ENDPOINT_URL"]
    return {
        "aws_access_key_id": os.environ["AWS_ACCESS_KEY_ID"],
        "aws_secret_access_key": os.environ["AWS_SECRET_ACCESS_KEY"],
        "aws_endpoint": endpoint,
        "aws_region": os.environ.get("AWS_REGION", "us-west-2"),
        "allow_http": str(endpoint.startswith("http://")).lower(),
    }


def filesystem() -> tuple[fs.FileSystem, str]:
    """Return the store's filesystem and the store root as a path on it."""
    uri = store_uri()
    if not is_object_store():
        return fs.LocalFileSystem(), uri
    scheme, host = os.environ["AWS_ENDPOINT_URL"].split("://", 1)
    s3 = fs.S3FileSystem(
        access_key=os.environ["AWS_ACCESS_KEY_ID"],
        secret_key=os.environ["AWS_SECRET_ACCESS_KEY"],
        endpoint_override=host,
        scheme=scheme,
        region=os.environ.get("AWS_REGION", "us-west-2"),
    )
    return s3, uri.removeprefix("s3://")


def table_names(layer: str) -> list[str]:
    """Names of the Lance tables in a layer folder, such as frames for canonical/frames.lance."""
    store_filesystem, root = filesystem()
    selector = fs.FileSelector(f"{root}/{layer}", allow_not_found=True)
    return sorted(
        info.base_name.removesuffix(".lance")
        for info in store_filesystem.get_file_info(selector)
        if info.type == fs.FileType.Directory and info.base_name.endswith(".lance")
    )


def table_uri(layer: str, name: str) -> str:
    return f"{store_uri()}/{layer}/{name}.lance"


def open_table(layer: str, name: str) -> lance.LanceDataset:
    return lance.dataset(table_uri(layer, name), storage_options=storage_options())
