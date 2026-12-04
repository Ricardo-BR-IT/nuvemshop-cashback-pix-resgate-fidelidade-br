import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook


def test_calculate_cashback_margin_default_payload():
    """
    1) Tests default sample payload on primary action 'calculate_cashback_margin'
    verifying exact numeric/dict invariants.
    """
    payload = {
        "store_id": 984521,
        "order_id": "ORD-2023-9912",
        "payment_method": "pix",
        "order_total_brl": 450.0,
        "net_margin_percentage": 34.5,
        "cashback_percentage": 5.0,
        "customer_cpf": "123.456.789-00"
    }
    tenant_ctx = {"merchant_name": "Nuvemshop Store BR", "merchant_city": "Sao Paulo"}

    result = execute_action("calculate_cashback_margin", payload, tenant_ctx)

    assert isinstance(result, dict)
    assert result["status"] == "success"
    assert result["action"] == "calculate_cashback_margin"
    assert result["store_id"] == 984521
    assert result["order_id"] == "ORD-2023-9912"

    metrics = result["metrics"]
    assert metrics["order_total_brl"] == 450.0
    assert metrics["payment_method"] == "pix"
    assert metrics["gateway_fee_brl"] == 4.46  # 450.0 * 0.0099 = 4.455 -> 4.46
    assert metrics["tax_amount_brl"] == 41.63  # 450.0 * 0.0925 = 41.625 -> 41.63
    assert metrics["gross_margin_value"] == 155.25  # 450.0 * 0.345 = 155.25
    assert metrics["true_net_profit_brl"] == 109.16  # 155.25 - 4.46 - 41.63 = 109.16
    assert metrics["requested_cashback_brl"] == 22.50  # 450.0 * 0.05 = 22.50
    assert metrics["approved_cashback_brl"] == 22.50
    assert metrics["is_margin_healthy"] is True
    assert isinstance(result["waterfall_breakdown"], list)
    assert len(result["waterfall_breakdown"]) == 6


def test_secondary_actions_edge_cases():
    """
    2) Tests secondary action(s) in ['calculate_cashback_margin', 'issue_pix_cashback', 'sync_customer_wallet']
    with realistic B2B edge-case values (e.g., invalid CPF rejection on issue_pix_cashback
    and tier determination on sync_customer_wallet).
    """
    tenant_ctx = {"merchant_name": "Test Store", "merchant_city": "Rio de Janeiro"}

    # Test issue_pix_cashback with an invalid CPF
    invalid_cpf_payload = {
        "store_id": 111,
        "order_id": "ORD-INV-01",
        "customer_cpf": "111.111.111-11",
        "order_total_brl": 100.0,
        "cashback_percentage": 10.0
    }
    res_issue = execute_action("issue_pix_cashback", invalid_cpf_payload, tenant_ctx)
    assert res_issue["status"] == "error"
    assert res_issue["error_code"] == "INVALID_CPF"

    # Test sync_customer_wallet with Diamante tier threshold (>= 5000.00)
    wallet_payload = {
        "store_id": 222,
        "total_lifetime_spent": 5500.00,
        "accumulated_cashback": 275.00,
        "redeemed_cashback": 50.00,
        "historical_orders_count": 12
    }
    res_wallet = execute_action("sync_customer_wallet", wallet_payload, tenant_ctx)
    assert res_wallet["status"] == "success"
    assert res_wallet["wallet"]["loyalty_tier"] == "Diamante"
    assert res_wallet["wallet"]["cashback_multiplier"] == 1.5
    assert res_wallet["wallet"]["current_balance_brl"] == 225.00


def test_handle_webhook_order_paid():
    """
    3) Tests handle_webhook(...) with a realistic 'nuvemshop' webhook event payload
    verifying handled is True.
    """
    event_type = "orders/paid"
    webhook_payload = {
        "store_id": 999888,
        "order_id": "ORD-WEBHOOK-99",
        "payment_method": "pix",
        "order_total_brl": 300.0,
        "net_margin_percentage": 40.0,
        "cashback_percentage": 5.0,
        "customer_cpf": "52998224725"  # A valid CPF for testing
    }
    tenant_ctx = {"merchant_name": "Webhook Merchant", "merchant_city": "Curitiba"}

    result = handle_webhook(event_type, webhook_payload, tenant_ctx)

    assert isinstance(result, dict)
    assert result["handled"] is True
    assert result["event_type"] == "orders/paid"
    assert result["classification"] == "payment_confirmed"
    assert result["action_executed"] == "issue_pix_cashback"
    assert "margin_analysis" in result
    assert "cashback_issuance" in result


def test_boundary_and_invalid_value_resilience():
    """
    4) Tests boundary / zero / invalid value resilience
    (e.g., zero order totals, malformed types, or unknown action fallbacks).
    """
    tenant_ctx = {"merchant_name": "Resilience Store", "merchant_city": "Belo Horizonte"}

    # Zero order total boundary test
    zero_payload = {
        "store_id": 404,
        "order_id": "ORD-ZERO",
        "order_total_brl": 0.0,
        "net_margin_percentage": 0.0,
        "cashback_percentage": 0.0
    }
    res_zero = execute_action("calculate_cashback_margin", zero_payload, tenant_ctx)
    assert res_zero["status"] == "success"
    assert res_zero["metrics"]["order_total_brl"] == 0.0
    assert res_zero["metrics"]["residual_margin_percentage"] == 0.0

    # Unknown action fallback test
    res_unknown = execute_action("unknown_action_type", zero_payload, tenant_ctx)
    assert res_unknown["status"] == "warning"
    assert res_unknown["action"] == "unknown_action_type"
    assert "result" in res_unknown

    # Malformed payload exception test (non-dict payload)
    with pytest.raises(ValueError, match="Payload must be a valid dictionary."):
        execute_action("calculate_cashback_margin", "not_a_dict", tenant_ctx)

    # Malformed tenant_ctx exception test (non-dict tenant_ctx)
    with pytest.raises(ValueError, match="Tenant context must be a valid dictionary."):
        execute_action("calculate_cashback_margin", {}, "not_a_dict")