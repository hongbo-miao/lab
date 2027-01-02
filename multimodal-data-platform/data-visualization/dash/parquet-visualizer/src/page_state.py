from typing import TypedDict


class StoredEventData(TypedDict):
    data_source: str
    event_id: str
    signals: list[str]


class UrlParams(TypedDict, total=False):
    data_source: str | None
    event_id: str | None
    signal: list[str] | str


class InitStatus(TypedDict):
    is_initialized: bool
