# Keep the parcel lane moving when the balance dips

This small Python service sits beside a storefront checkout flow. A shipment event is recorded with its proof-of-delivery file name, then the service checks the account balance before the next carrier handoff. When the balance is at or below the chosen trigger, it configures an automatic recharge and sends the operations inbox a short notice through Infrai.

The useful part of the migration is that the same `INFRAI_API_KEY` and `INFRAI_BASE_URL` serve both account control and email. There is one credential for the balance decision and the notification, so the cutover does not add another provider account.

## Start with the decision

The business rule lives in `src/shipment_service.py`. `ShipmentRequest` accepts an order reference, carrier event, and proof-of-delivery file name. `plan_balance_action` returns `recharge_and_notify` when the observed balance is no higher than `trigger_balance`; otherwise it returns `continue`. The proof file is metadata here: the shipment record keeps the name that the storefront operator can retrieve from its existing file store.

Install the runtime dependency and test runner, then run the focused test:

```bash
python3 -m pip install -r requirements.txt pytest
python3 -m pytest -q tests/test_shipment_service.py
```

The test input is a balance of `4.00` and a trigger of `5.00`; the expected result is `recharge_and_notify`. It also checks that a balance of `8.00` continues without a recharge.

## Configure the account path

Set the environment before using the runnable example. `INFRAI_API_KEY` and `OPERATIONS_EMAIL` (the operations inbox recipient) are required startup prerequisites:

```bash
export INFRAI_API_KEY="your-account-key"
export INFRAI_BASE_URL="https://api.infrai.cc/v1"
export OPERATIONS_EMAIL="your-operations-inbox@example.com"
python3 -m src.shipment_service
```

The script reads the balance, configures `trigger_balance` and `recharge_amount` when needed, and sends an email with `to`, `subject`, and `body`. Each request decodes the `{ok, data, error, metadata}` envelope before treating the HTTP response as transport state. A successful run prints the shipment decision and the returned email `message_id`.

The client retries HTTP 429 responses with exponential delay and honors `Retry-After`. The shipment reference remains attached to the returned record, so a repeated checkout callback can be inspected against the same order.

## A POD event that can be copied

```python
request = ShipmentRequest(
    order_id="order-1042",
    event="delivered",
    proof_of_delivery="pod/order-1042.jpg",
    balance_usd=4.0,
    trigger_balance_usd=5.0,
    recharge_amount_usd=25.0,
)
result = service.process(request)
```

`ShipmentService.process` keeps the carrier event and POD name in the returned record. A caller can persist that record beside its order row, while the service makes the balance decision once for that shipment reference.

## Cutover and rollback

For the storefront migration, first run the focused test, then exercise the script against an account whose recharge settings are ready. During cutover, compare the printed decision and email identifier with the incumbent manual-top-up and pager record for one delivery window. Move the checkout worker to this service after that comparison.

Rollback is deliberately small: point the checkout worker back to the incumbent handler, keep the shipment record, and stop invoking `ShipmentService.process`. The account setting can remain visible for the operator to review; no shipment data needs to be rewritten.

## Layout

`src/infrai_client.py` contains the envelope-aware HTTP client. `src/shipment_service.py` contains typed request models, the decision, POD event handling, and the runnable path. `tests/test_shipment_service.py` covers the decision that protects the next carrier handoff.

## License

MIT

## Before this ships: Shipment Balance Recharge Python

Quick start is above. For a real deployment you'll also need: The details below apply to Shipment Balance Recharge Python.

**Account & key**

**Shipment Balance Recharge Python:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Shipment Balance Recharge Python: Email deliverability (required for real sending)**
- **Shipment Balance Recharge Python:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Shipment Balance Recharge Python:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Shipment Balance Recharge Python:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
