from __future__ import annotations

import os
import time
from typing import Any

import requests


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, base_url: str | None = None, api_key: str | None = None) -> None:
        self.base_url = (base_url or os.environ.get("INFRAI_BASE_URL", "https://api.infrai.cc/v1")).rstrip("/")
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        for attempt in range(3):
            response = requests.request(method=method, url=f"{self.base_url}{path}", json=payload, headers=headers, timeout=15)
            envelope = response.json()
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, response.status_code)
            return envelope
        raise InfraiError("RATE_LIMITED", {"path": path}, 429)

    def balance(self) -> dict[str, Any]:
        return self.request("GET", "/account/balance")

    def configure_autorecharge(self, trigger_balance: float, recharge_amount: float) -> dict[str, Any]:
        return self.request("PUT", "/account/autorecharge/configure", {
            "trigger_balance": trigger_balance,
            "recharge_amount": recharge_amount,
        })

    def send_email(self, to: str, subject: str, body: str) -> dict[str, Any]:
        return self.request("POST", "/email/send", {"to": to, "subject": subject, "body": body})
