from __future__ import annotations

import json
import os
import time
from typing import Any

import requests

from memory_store import write_error


def post_card(card: dict[str, Any], *, context: dict[str, Any] | None = None) -> dict[str, Any]:
    webhook_url = os.getenv("POWER_AUTOMATE_WEBHOOK_URL", "").strip()
    if not webhook_url:
        return {
            "ok": False,
            "skipped": True,
            "reason": "POWER_AUTOMATE_WEBHOOK_URL is not configured.",
            "card": card,
        }

    payload = {
        "adaptive_card": card,
        "adaptive_card_json": json.dumps(card),
        "context": context or {},
    }
    last_error = None
    for attempt in range(1, 4):
        try:
            response = requests.post(webhook_url, json=payload, timeout=(10, 60), headers={"Connection": "close"})
            response.raise_for_status()
            return {"ok": True, "status_code": response.status_code}
        except requests.RequestException as exc:
            last_error = exc
            if attempt < 3:
                time.sleep(2 * attempt)

    write_error(
        step="post_card",
        error_code="TEAMS_POST_FAILED",
        error_message=str(last_error),
        payload={"context": context or {}},
    )
    return {"ok": False, "error": str(last_error)}
