from __future__ import annotations

import os
from typing import Any


def enrich_from_erp(fields: dict[str, Any]) -> dict[str, Any]:
    """Read-only ERP enrichment hook.

    V1 keeps this as a no-mutation interface until the exact ERP endpoint,
    authentication, and field mapping are confirmed.
    """
    if os.getenv("ERP_LOOKUP_ENABLED", "false").strip().lower() != "true":
        return {
            "enabled": False,
            "source": "erp",
            "matched": False,
            "note": "ERP lookup disabled. Set ERP_LOOKUP_ENABLED=true after lookup flow is recorded.",
            "data": {},
        }

    identifiers = _identifiers(fields)
    return {
        "enabled": True,
        "source": "erp",
        "matched": False,
        "identifiers": identifiers,
        "note": "ERP lookup interface is ready; endpoint implementation is pending confirmed ERP access.",
        "data": {},
    }


def _identifiers(fields: dict[str, Any]) -> dict[str, str]:
    keys = ("sales_order_number", "po_number", "customer_code")
    return {key: str(fields.get(key) or "").strip() for key in keys if str(fields.get(key) or "").strip()}
