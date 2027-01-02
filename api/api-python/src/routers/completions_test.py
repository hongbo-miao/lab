from unittest.mock import MagicMock

from app import app
from fastapi.testclient import TestClient

client = TestClient(app)


class TestCreateChatCompletion:
    def test_returns_400_without_user_message(self) -> None:
        app.state.document_context = None
        app.state.memory_client = MagicMock()

        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "test",
                "messages": [{"role": "system", "content": "Be brief"}],
            },
        )

        assert response.status_code == 400
