import asyncio
from unittest.mock import AsyncMock, Mock

from nats.js.errors import KeyNotFoundError
from shared.partition.services.release_partition import release_partition


class TestReleasePartition:
    def test_deletes_own_lease_at_its_revision(self) -> None:
        key_value_store = Mock(
            get=AsyncMock(return_value=Mock(value=b"subscriber-1", revision=7)),
            delete=AsyncMock(),
        )

        asyncio.run(release_partition(key_value_store, 0, "subscriber-1"))

        key_value_store.delete.assert_awaited_once_with("partition.0", last=7)

    def test_keeps_lease_of_new_owner(self) -> None:
        key_value_store = Mock(
            get=AsyncMock(return_value=Mock(value=b"subscriber-2", revision=8)),
            delete=AsyncMock(),
        )

        asyncio.run(release_partition(key_value_store, 0, "subscriber-1"))

        key_value_store.delete.assert_not_awaited()

    def test_skips_expired_lease(self) -> None:
        key_value_store = Mock(
            get=AsyncMock(side_effect=KeyNotFoundError()),
            delete=AsyncMock(),
        )

        asyncio.run(release_partition(key_value_store, 0, "subscriber-1"))

        key_value_store.delete.assert_not_awaited()
