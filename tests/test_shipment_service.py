from src.shipment_service import plan_balance_action


def test_balance_decides_recharge_before_carrier_handoff() -> None:
    assert plan_balance_action(4.0, 5.0) == "recharge_and_notify"
    assert plan_balance_action(8.0, 5.0) == "continue"
