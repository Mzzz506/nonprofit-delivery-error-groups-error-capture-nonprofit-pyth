import json

import httpx
import pytest
from fastapi.testclient import TestClient

from nonprofit_service import receipt_service

from nonprofit_service.infrai_client import InfraiClient


def test_drain_requires_and_forwards_queue(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/v1/queue/consume"
        calls.append(json.loads(request.content))
        return httpx.Response(200, json={"ok": True, "data": {"messages": []}})

    with InfraiClient(api_key="test-key", transport=httpx.MockTransport(handler)).http as http:
        infrai = InfraiClient(api_key="test-key")
        infrai.http.close()
        infrai.http = http
        monkeypatch.setattr(receipt_service, "client", lambda: infrai)
        with TestClient(receipt_service.service) as service:
            assert service.post("/worker/drain", json={}).status_code == 422
            response = service.post("/worker/drain", json={"queue": "test-queue"})

    assert response.status_code == 200
    assert calls == [{"queue": "test-queue", "max_messages": 10, "visibility_timeout": 60}]


def test_client_retries_rate_limit_and_preserves_idempotency_key() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(
                429,
                headers={"Retry-After": "0"},
                json={"ok": False, "data": None, "error": {"code": "RATE_LIMITED"}, "metadata": {}},
            )
        return httpx.Response(200, json={"ok": True, "data": {"event_id": "evt_1"}, "error": None, "metadata": {}})

    client = InfraiClient(
        api_key="test-key",
        transport=httpx.MockTransport(handler),
        sleep=lambda _: None,
    )
    result = client.capture_exception({"exception": {"type": "ValueError"}}, "delivery-17")

    assert result == {"event_id": "evt_1"}
    assert len(calls) == 2
    assert {call.headers["Idempotency-Key"] for call in calls} == {"delivery-17"}

