from __future__ import annotations

import os
from typing import Any


def enrich_from_salesforce(fields: dict[str, Any]) -> dict[str, Any]:
    """Read-only Salesforce enrichment hook.

    V1 intentionally does not automate portal search until the exact Salesforce
    lookup path and fields are recorded. The interface is stable so the webhook
    can start using enrichment without changing its request contract later.
    """
    if os.getenv("SALESFORCE_LOOKUP_ENABLED", "false").strip().lower() != "true":
        return {
            "enabled": False,
            "source": "salesforce",
            "matched": False,
            "note": "Salesforce lookup disabled. Set SALESFORCE_LOOKUP_ENABLED=true after lookup flow is recorded.",
            "data": {},
        }

    identifiers = _identifiers(fields)
    return {
        "enabled": True,
        "source": "salesforce",
        "matched": False,
        "identifiers": identifiers,
        "note": "Salesforce lookup interface is ready; portal/API implementation is pending recorded steps.",
        "data": {},
    }


def _identifiers(fields: dict[str, Any]) -> dict[str, str]:
    keys = ("contract_number", "sales_order_number", "po_number", "customer_code")
    return {key: str(fields.get(key) or "").strip() for key in keys if str(fields.get(key) or "").strip()}
