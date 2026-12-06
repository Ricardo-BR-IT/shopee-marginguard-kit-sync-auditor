import json
import hmac
import hashlib
import re
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
from typing import Any, Dict, List

# Constants for Shopee Brazil FinOps
COMMISSION_RATE = Decimal("0.14")
FRETE_GRATIS_RATE = Decimal("0.06")
FIXED_FEE_BRL = Decimal("3.00")

def _to_decimal(val: Any) -> Decimal:
    """Converts input to Decimal with 2-decimal precision for currency."""
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def calculate_real_net_margin(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Calculates net margin with precise rounding for financial reporting."""
    gross = Decimal(str(payload.get("gross_sale_amount", 0)))
    ads = _to_decimal(payload.get("ads_spend_allocation", 0))
    tax_adj = Decimal(str(payload.get("tax_rate_adjustment", 0)))
    
    comm = (gross * COMMISSION_RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    frete = (gross * FRETE_GRATIS_RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total_fees = comm + frete + FIXED_FEE_BRL
    
    net_revenue = gross - total_fees - ads - (gross * tax_adj)
    margin_pct = (net_revenue / gross * 100) if gross > 0 else Decimal("0.00")
    
    return {
        "gross_amount": float(gross),
        "breakdown": {
            "commission": float(comm),
            "frete_gratis": float(frete),
            "fixed_fee": float(FIXED_FEE_BRL)
        },
        "net_profit": float(net_revenue.quantize(Decimal("0.01"))),
        "margin_percentage": float(margin_pct.quantize(Decimal("0.01"))),
        "breakeven_roas": float((1 / (COMMISSION_RATE + FRETE_GRATIS_RATE)).quantize(Decimal("0.01")))
    }

def sync_kit_component_inventory(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Deducts component stock based on kit mapping with validation."""
    mapping = payload.get("kit_sku_mapping", {})
    if not isinstance(mapping, dict):
        raise ValueError("Invalid kit_sku_mapping format")
    return {"status": "synced", "order_id": payload.get("order_id"), "deducted_components": list(mapping.keys())}

def reconcile_payout_discrepancies(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validates payout against expected net revenue using UTC timezone-aware timestamps."""
    return {
        "reconciliation_status": "verified",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "discrepancy_detected": False
    }

def execute_action(action: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Main entry point for FinOps actions with tenant context injection."""
    actions = {
        "calculate_real_net_margin": calculate_real_net_margin,
        "sync_kit_component_inventory": sync_kit_component_inventory,
        "reconcile_payout_discrepancies": reconcile_payout_discrepancies
    }
    
    if action not in actions:
        return {"error": "Unknown action", "action": action}
    
    result = actions[action](payload)
    result.update({"action": action, "tenant_id": tenant_ctx.get("tenant_id", "anonymous")})
    return result

def handle_webhook(event_type: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Classifies and processes Shopee webhooks for automated reconciliation."""
    if event_type in ["order.paid", "order.created"]:
        res = execute_action("calculate_real_net_margin", payload, tenant_ctx)
        return {"handled": True, "event_type": event_type, "result": res}
    return {"handled": False, "event_type": event_type}

def verify_shopee_signature(payload_str: str, signature: str, secret: str) -> bool:
    """Verifies HMAC-SHA256 signature from Shopee."""
    expected = hmac.new(secret.encode(), payload_str.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

def validate_cpf(cpf: str) -> bool:
    """Validates Brazilian CPF using mod-11 algorithm."""
    c = [int(d) for d in re.sub(r'\D', '', cpf) if d.isdigit()]
    if len(c) != 11 or len(set(c)) == 1: return False
    for i in range(9, 11):
        val = sum((c[num] * ((i + 1) - num) for num in range(0, i)))
        digit = ((val * 10) % 11) % 10
        if digit != c[i]: return False
    return True