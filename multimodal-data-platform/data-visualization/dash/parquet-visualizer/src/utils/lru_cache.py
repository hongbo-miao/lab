import logging
from collections import OrderedDict
from typing import Any

from config import MAX_CACHE_SIZE

logger = logging.getLogger(__name__)


class LRUCache(OrderedDict):
    def __init__(self, maxsize: int = MAX_CACHE_SIZE) -> None:
        self.maxsize = maxsize
        super().__init__()

    def __getitem__(self, key: Any) -> Any:  # noqa: ANN401
        # Move accessed item to end to mark it as most recently used
        if key in self:
            self.move_to_end(key)
        return super().__getitem__(key)

    def __setitem__(self, key: Any, value: Any) -> None:  # noqa: ANN401
        # If key exists, move it to the end for LRU tracking
        if key in self:
            self.move_to_end(key)
        # Add new item
        super().__setitem__(key, value)
        # Remove oldest item if cache is full
        if len(self) > self.maxsize:
            oldest = next(iter(self))
            del self[oldest]
            logger.info(f"Cache full: Removed oldest item {oldest}")
