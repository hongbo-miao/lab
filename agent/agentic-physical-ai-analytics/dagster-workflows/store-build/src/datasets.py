"""Where a source's data sits in the raw layer, and the dataset folders its rules match."""

import fnmatch
import json
from dataclasses import dataclass

from experiments import Fetch, Source
from pyarrow import fs


@dataclass(frozen=True)
class DatasetFolder:
    domain: str
    name: str  # folder path relative to the source root, e.g. sim/paraflex_grab_cube_v3
    root: str  # absolute path on the store filesystem


def source_root(store_root: str, fetch: Fetch) -> str:
    """Raw folder of a source's data, shared by every experiment that reads the same data."""
    return f"{store_root}/raw/{fetch.raw_key}"


def find_dataset_folders(
    filesystem: fs.FileSystem,
    root: str,
    source: Source,
) -> list[DatasetFolder]:
    """Folders matching each dataset rule, walking one path segment at a time."""
    found: list[DatasetFolder] = []
    for rule in source.datasets:
        candidates = [""]
        for segment in rule.glob.strip("/").split("/"):
            next_candidates: list[str] = []
            for relative in candidates:
                base = f"{root}/{relative}".rstrip("/")
                if filesystem.get_file_info(base).type != fs.FileType.Directory:
                    continue
                next_candidates.extend(
                    f"{relative}/{info.base_name}".lstrip("/")
                    for info in filesystem.get_file_info(fs.FileSelector(base))
                    if info.type == fs.FileType.Directory
                    and fnmatch.fnmatchcase(info.base_name, segment)
                )
            candidates = next_candidates
        found.extend(
            DatasetFolder(rule.domain, relative, f"{root}/{relative}")
            for relative in candidates
        )
    return sorted(found, key=lambda folder: (folder.domain, folder.name))


def read_json(filesystem: fs.FileSystem, path: str) -> dict:
    with filesystem.open_input_stream(path) as stream:
        return json.loads(stream.read())
