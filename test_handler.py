import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

@pytest.fixture
def tenant():
    return {"tenant_id": "SHP_BR_001"}

def test_calculate_real_net_margin_standard_payload(tenant):
    """Verifies financial calculation logic with standard Shopee fee structure."""
    payload = {
        "gross_sale_amount": 150.0,
        "ads_spend_allocation": 12.5,
        "tax_rate_adjustment": 0.04
    }
    result = execute_action("calculate_real_net_margin", payload, tenant)
    
    # Fees: Comm (150*0.14=21.00), Frete (150*0.06=9.00), Fixed (3.00) = 33.00
    # Tax: 150 * 0.04 = 6.00
    # Net: 150 - 33.00 - 12.50 - 6.00 = 98.50
    assert result["net_profit"] == 98.50
    assert result["breakdown"]["commission"] == 21.00
    assert result["breakdown"]["fixed_fee"] == 3.00
    assert result["tenant_id"] == "SHP_BR_001"
    assert result["action"] == "calculate_real_net_margin"

def test_sync_kit_component_inventory_edge_case(tenant):
    """Verifies inventory deduction logic for complex kit mappings."""
    payload = {
        "order_id": "ORD-999",
        "kit_sku_mapping": {"KIT_A": ["SKU_1", "SKU_2"], "KIT_B": ["SKU_3"]}
    }
    result = execute_action("sync_kit_component_inventory", payload, tenant)
    
    assert result["status"] == "synced"
    assert "KIT_A" in result["deducted_components"]
    assert len(result["deducted_components"]) == 2

def test_handle_webhook_order_paid(tenant):
    """Verifies webhook routing for order events."""
    payload = {"gross_sale_amount": 100.0}
    result = handle_webhook("order.paid", payload, tenant)
    
    assert result["handled"] is True
    assert result["event_type"] == "order.paid"
    assert "result" in result
    assert result["result"]["gross_amount"] == 100.0

def test_boundary_and_invalid_values(tenant):
    """Verifies resilience against zero values and unknown actions."""
    # Zero gross sale
    zero_res = execute_action("calculate_real_net_margin", {"gross_sale_amount": 0}, tenant)
    assert zero_res["net_profit"] == -3.00  # Only fixed fee remains
    assert zero_res["margin_percentage"] == 0.00
    
    # Unknown action
    unknown_res = execute_action("invalid_action", {}, tenant)
    assert "error" in unknown_res
    assert unknown_res["action"] == "invalid_action"
    
    # Invalid mapping type
    with pytest.raises(ValueError, match="Invalid kit_sku_mapping format"):
        execute_action("sync_kit_component_inventory", {"kit_sku_mapping": "not_a_dict"}, tenant)

def test_reconcile_payout_discrepancies(tenant):
    """Verifies reconciliation status response."""
    result = execute_action("reconcile_payout_discrepancies", {}, tenant)
    assert result["reconciliation_status"] == "verified"
    assert result["discrepancy_detected"] is False
    assert "timestamp" in result

def test_webhook_unhandled_event(tenant):
    """Verifies that unsupported events return handled=False."""
    result = handle_webhook("order.cancelled", {}, tenant)
    assert result["handled"] is False
    assert result["event_type"] == "order.cancelled"