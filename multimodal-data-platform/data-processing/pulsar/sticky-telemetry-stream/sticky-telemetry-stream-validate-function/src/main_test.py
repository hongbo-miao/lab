import importlib
import sys
from unittest.mock import MagicMock

import pulsar
import pytest


class TestMain:
    def test_stops_when_consumer_is_closed(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setitem(
            sys.modules,
            "shared.telemetry.utils.validate_telemetry_protobuf",
            MagicMock(),
        )
        client = MagicMock(spec=pulsar.Client)
        client.subscribe.return_value.receive.side_effect = [
            pulsar.Timeout,
            pulsar.AlreadyClosed,
        ]
        monkeypatch.setattr(pulsar, "Client", lambda _: client)

        with pytest.raises(pulsar.AlreadyClosed):
            importlib.import_module("main").main()

        client.close.assert_called_once()
