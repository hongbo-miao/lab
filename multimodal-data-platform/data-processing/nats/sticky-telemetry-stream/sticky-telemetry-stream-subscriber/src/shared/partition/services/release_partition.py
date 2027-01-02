import logging

from nats.js.errors import KeyNotFoundError
from nats.js.kv import KeyValue

logger = logging.getLogger(__name__)


async def release_partition(
    key_value_store: KeyValue,
    partition_index: int,
    subscriber_id: str,
) -> None:
    key = f"partition.{partition_index}"
    try:
        lease = await key_value_store.get(key)
        if lease.value != subscriber_id.encode():
            logger.warning(
                f"Subscriber {subscriber_id}: partition {partition_index} has a new owner, "
                f"skipping release",
            )
            return
        # The revision check keeps a claim made after the read above
        await key_value_store.delete(key, last=lease.revision)
        logger.info(
            f"Subscriber {subscriber_id}: released partition {partition_index}",
        )
    except KeyNotFoundError:
        logger.warning(
            f"Subscriber {subscriber_id}: no longer holds partition {partition_index}, "
            f"skipping release",
        )
    except Exception:
        logger.exception(
            f"Subscriber {subscriber_id}: failed to release partition {partition_index}",
        )
