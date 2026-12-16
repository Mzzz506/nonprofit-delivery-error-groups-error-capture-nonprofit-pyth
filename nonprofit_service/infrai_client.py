import os
import time
import uuid
from dataclasses import dataclass
from typing import Any, Callable

import httpx


BASE_URL = os.environ.get("INFRAI_BASE_URL", "https://api.infrai.cc")


@dataclass
class InfraiError(Exception):
    code: str
    detail: dict[str, Any]
    status_code: int

    def __str__(self) -> str:
        return f"{self.code}: {self.detail.get('message', 'Infrai request rejected')}"


class InfraiClient:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = BASE_URL,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.sleep = sleep
        self.http = httpx.Client(base_url=base_url, transport=transport, timeout=15.0)

    def request(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        for attempt in range(4):
            response = self.http.request(method=method, url=path, json=payload, headers=headers)
            try:
                envelope = response.json()
            except ValueError:
                response.raise_for_status()
                raise RuntimeError("Infrai returned a non-JSON response")

            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                if response.status_code == 429 and attempt < 3:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else float(2**attempt)
                    self.sleep(delay)
                    continue
                raise InfraiError(
                    code=str(error.get("code", "INFRAI_REJECTED")),
                    detail=error,
                    status_code=response.status_code,
                )

            if response.status_code >= 500:
                response.raise_for_status()
            return envelope.get("data") or {}

        raise RuntimeError("Retry budget exhausted")

    def capture_exception(self, exception: dict[str, Any], event_id: str) -> dict[str, Any]:
        # Canonical capability: infrai.errors.capture
        return self.request(
            "POST",
            "/v1/errors/capture",
            payload=exception,
            idempotency_key=event_id,
        )

    def consume(self, queue: str, max_messages: int, visibility_timeout: int) -> dict[str, Any]:
        return self.request(
            "POST",
            "/v1/queue/consume",
            payload={
                "queue": queue,
                "max_messages": max_messages,
                "visibility_timeout": visibility_timeout,
            },
            idempotency_key=str(uuid.uuid4()),
        )

