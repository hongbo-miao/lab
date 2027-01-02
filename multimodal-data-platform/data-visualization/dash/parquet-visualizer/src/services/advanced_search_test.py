from services.advanced_search import advanced_search


class TestAdvancedSearch:
    def test_finds_signals_by_name(self) -> None:
        signals = ["_time", "motor_current", "motor_temperature"]

        assert advanced_search(signals, "temp", "motor", "event-1") == [
            "motor_temperature",
        ]

    def test_keeps_searches_separate_per_data_source_and_event(self) -> None:
        motor = ["_time", "motor_temperature"]
        battery = ["_time", "battery_temperature"]
        renamed = ["_time", "cell_temperature"]

        assert advanced_search(motor, "temperature", "motor", "event-2") == motor[1:]
        assert (
            advanced_search(battery, "temperature", "battery", "event-2") == battery[1:]
        )
        assert (
            advanced_search(renamed, "temperature", "battery", "event-3") == renamed[1:]
        )

    def test_keeps_search_index_separate_per_data_source(self) -> None:
        motor = ["_time", "motor_current"]
        battery = ["_time", "battery_voltage"]

        advanced_search(motor, "motor_current", "motor", "event-4")

        assert (
            advanced_search(battery, "battery_voltage low", "battery", "event-4")
            == battery[1:]
        )
