from main import app


class TestMain:
    def test_serves_page(self) -> None:
        response = app.server.test_client().get("/")

        assert response.status_code == 200
        assert "Parquet Visualizer" in response.text

    def test_searches_signals_of_selected_data_source(self) -> None:
        client = app.server.test_client()
        output = next(
            dependency["output"]
            for dependency in client.get("/_dash-dependencies").json
            if "signal-dropdown.options" in dependency["output"]
        )

        for data_source in ["motor", "battery"]:
            signal = f"{data_source}_temperature"
            stored_data = {
                "data_source": data_source,
                "event_id": "event-1",
                "signals": ["_time", signal],
            }
            response = client.post(
                "/_dash-update-component",
                json={
                    "output": output,
                    "outputs": [
                        {"id": "signal-dropdown", "property": "options"},
                        {
                            "id": "signal-dropdown",
                            "property": output.strip(".").split("...")[1].split(".")[1],
                        },
                    ],
                    "inputs": [
                        {"id": "debounced-search", "property": "data", "value": "temp"},
                        {
                            "id": "stored-event-data",
                            "property": "data",
                            "value": stored_data,
                        },
                    ],
                    "state": [
                        {"id": "signal-dropdown", "property": "value", "value": None},
                        {"id": "url-parameters", "property": "data", "value": {}},
                    ],
                    "changedPropIds": ["debounced-search.data"],
                },
            )

            assert response.json["response"]["signal-dropdown"]["options"] == [
                {"label": signal, "value": signal},
            ]
