from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parents[1]
MEMORY_PATH = BASE_DIR / "Memory" / "memory.json"
ACTIVITY_LOG_PATH = BASE_DIR / "Logs" / "activity.log"
ERROR_LOG_PATH = BASE_DIR / "Logs" / "error.log"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def default_memory() -> dict[str, Any]:
    return {
        "agent": "O360 Ticket Logging Agent",
        "created_on": "2026-07-06",
        "last_run": None,
        "last_action": None,
        "state": {
            "pending_items": [],
            "completed_items": [],
            "run_history": [],
        },
        "known_issues": [],
        "field_mapping_notes": [],
        "enrichment_notes": [],
    }


def read_memory() -> dict[str, Any]:
    if not MEMORY_PATH.exists():
        return default_memory()
    return json.loads(MEMORY_PATH.read_text(encoding="utf-8"))


def write_memory(memory: dict[str, Any], action: str) -> None:
    MEMORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    memory["last_run"] = utc_now()
    memory["last_action"] = action
    MEMORY_PATH.write_text(json.dumps(memory, indent=2), encoding="utf-8")


def append_history(step: str, status: str, detail: str, extra: dict[str, Any] | None = None) -> None:
    memory = read_memory()
    history = memory.setdefault("state", {}).setdefault("run_history", [])
    history.append(
        {
            "timestamp": utc_now(),
            "step": step,
            "status": status,
            "detail": detail,
            "extra": extra or {},
        }
    )
    memory["state"]["run_history"] = history[-250:]
    write_memory(memory, detail)


def save_pending_request(request_id: str, request_data: dict[str, Any]) -> None:
    memory = read_memory()
    pending = memory.setdefault("state", {}).setdefault("pending_items", [])
    pending = [item for item in pending if item.get("request_id") != request_id]
    pending.append(
        {
            "request_id": request_id,
            "status": "pending_confirmation",
            "created_at": utc_now(),
            "last_updated": utc_now(),
            "data": request_data,
        }
    )
    memory["state"]["pending_items"] = pending[-200:]
    write_memory(memory, f"saved pending O360 request {request_id}")


def get_pending_request(request_id: str) -> dict[str, Any] | None:
    memory = read_memory()
    for item in memory.get("state", {}).get("pending_items", []):
        if item.get("request_id") == request_id:
            return item
    return None


def complete_request(request_id: str, ticket_result: dict[str, Any]) -> None:
    memory = read_memory()
    state = memory.setdefault("state", {})
    pending = state.setdefault("pending_items", [])
    match = None
    remaining = []
    for item in pending:
        if item.get("request_id") == request_id:
            match = item
        else:
            remaining.append(item)
    state["pending_items"] = remaining
    completed = state.setdefault("completed_items", [])
    completed.append(
        {
            "request_id": request_id,
            "completed_at": utc_now(),
            "request": match,
            "ticket": ticket_result,
        }
    )
    state["completed_items"] = completed[-200:]
    write_memory(memory, f"completed O360 request {request_id}")


def write_activity(step: str, detail: str, payload: dict[str, Any] | None = None) -> None:
    ACTIVITY_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": utc_now(),
        "agent": "O360 Ticket Logging Agent",
        "step": step,
        "detail": detail,
        "payload": payload or {},
    }
    with ACTIVITY_LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=True) + "\n")


def write_error(
    *,
    step: str,
    error_code: str,
    error_message: str,
    payload: dict[str, Any] | None = None,
    request_id: str | None = None,
    ticket_id: str | None = None,
) -> None:
    ERROR_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": utc_now(),
        "agent": "O360 Ticket Logging Agent",
        "step": step,
        "error_code": error_code,
        "error_message": error_message,
        "payload": payload or {},
        "request_id": request_id,
        "ticket_id": ticket_id,
        "resolution_status": "pending",
    }
    with ERROR_LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=True) + "\n")
