import json

import httpx
import pytest
import upload_dashboard
from dashboard import build_dashboard


class TestUploadDashboard:
    def test_uploads_dashboard(self, monkeypatch: pytest.MonkeyPatch) -> None:
        requests: list[httpx.Request] = []

        def handle_request(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(200)

        client = httpx.Client(transport=httpx.MockTransport(handle_request))
        monkeypatch.setattr(httpx, "Client", lambda: client)

        upload_dashboard.upload_to_grafana(build_dashboard())

        assert requests[0].method == "PUT"
        assert requests[0].url.path == (
            "/apis/dashboard.grafana.app/v2/namespaces/default/dashboards/python-generated-example-dashboard"
        )
        assert len(json.loads(requests[0].content)["spec"]["elements"]) == 3
