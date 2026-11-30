from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import asdict, dataclass

from .infrai_client import InfraiClient


@dataclass(frozen=True)
class ShipmentRequest:
    order_id: str
    event: str
    proof_of_delivery: str
    balance_usd: float
    trigger_balance_usd: float
    recharge_amount_usd: float


def plan_balance_action(balance_usd: float, trigger_balance_usd: float) -> str:
    return "recharge_and_notify" if balance_usd <= trigger_balance_usd else "continue"


def verify_webhook(raw_body: bytes, signature: str, secret: str) -> bool:
    expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


class ShipmentService:
    def __init__(self, client: InfraiClient, operations_email: str) -> None:
        self.client = client
        self.operations_email = operations_email

    def process(self, request: ShipmentRequest) -> dict[str, object]:
        action = plan_balance_action(request.balance_usd, request.trigger_balance_usd)
        email_id = None
        if action == "recharge_and_notify":
            self.client.configure_autorecharge(request.trigger_balance_usd, request.recharge_amount_usd)
            message = f"Shipment {request.order_id} reached {request.event}; balance recharge was configured. POD: {request.proof_of_delivery}"
            email_id = self.client.send_email(self.operations_email, "Recharge configured for shipment lane", message)["data"]["message_id"]
        return {"shipment": asdict(request), "action": action, "message_id": email_id}


def main() -> None:
    client = InfraiClient()
    balance_data = client.balance().get("data", {})
    balance = float(balance_data.get("balance_usd", 0))
    request = ShipmentRequest("order-1042", "delivered", "pod/order-1042.jpg", balance, 5.0, 25.0)
    result = ShipmentService(client, os.environ["OPERATIONS_EMAIL"]).process(request)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
