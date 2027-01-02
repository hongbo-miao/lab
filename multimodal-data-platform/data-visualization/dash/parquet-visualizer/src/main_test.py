from main import app


class TestMain:
    def test_serves_page(self) -> None:
        response = app.server.test_client().get("/")

        assert response.status_code == 200
        assert "Parquet Visualizer" in response.text
