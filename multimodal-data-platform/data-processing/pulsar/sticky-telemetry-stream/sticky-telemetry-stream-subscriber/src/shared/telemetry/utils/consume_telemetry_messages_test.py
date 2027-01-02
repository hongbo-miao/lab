from unittest.mock import Mock

import pulsar
import pytest
from shared.telemetry.utils.consume_telemetry_messages import (
    consume_telemetry_messages,
)


class TestConsumeTelemetryMessages:
    def test_stops_when_consumer_is_closed(self) -> None:
        consumer = Mock(spec=pulsar.Consumer)
        consumer.receive.side_effect = [pulsar.Timeout, pulsar.AlreadyClosed]

        with pytest.raises(pulsar.AlreadyClosed):
            consume_telemetry_messages(consumer, "subscriber-1", 1000)
