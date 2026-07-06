from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from jira_client import JiraApiError, JiraClient, JiraConfigError, ticket_url
from memory_store import (
    append_history,
    complete_request,
    get_pending_request,
    save_pending_request,
    write_activity,
    write_error,
)
from notify_teams import post_card
from teams_cards import build_confirmation_card, build_failure_card, build_success_card
from ticket_builder import build_intake_request, build_jira_payload, merge_confirmation, validate_for_create


app = FastAPI(title="O360 Ticket Logging Agent")


class O360IntakeRequest(BaseModel):
    text: str | None = None
    message_text: str | None = None
    sender_name: str | None = None
    sender_email: str | None = None
    sender_id: str | None = None
    channel_name: str | None = None
    conversation_id: str | None = None
    message_id: str | None = None
    attachments: list[dict[str, Any]] = Field(default_factory=list)

    model_config = {"extra": "allow"}


class O360ConfirmRequest(BaseModel):
    request_id: str
    summary: str | None = None
    description: str | None = None
    priority: str | None = None
    requested_action: str | None = None
    request_type: str | None = None
    issue_type: str | None = None
    contract_number: str | None = None
    sales_order_number: str | None = None
    po_number: str | None = None
    customer: str | None = None
    customer_code: str | None = None
    plant: str | None = None
    division: str | None = None
    impact: str | None = None

    model_config = {"extra": "allow"}


class O360CreateRequest(BaseModel):
    summary: str
    description: str
    priority: str = "P3"
    request_type: str = "Order support"
    issue_type: str = "Task"
    contract_number: str | None = None
    sales_order_number: str | None = None
    po_number: str | None = None
    customer: str | None = None
    plant: str | None = None
    division: str | None = None
    requested_action: str | None = None
    impact: str | None = None

    model_config = {"extra": "allow"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "o360-ticket-logging-agent", "status": "ok"}


@app.post("/o360/intake")
def intake(request: O360IntakeRequest) -> JSONResponse:
    payload = request.model_dump()
    try:
        request_data = build_intake_request(payload)
        save_pending_request(request_data["request_id"], request_data)
        append_history(
            "intake",
            "success",
            f"Saved pending O360 request {request_data['request_id']}",
            {"request_id": request_data["request_id"], "warnings": request_data.get("warnings", [])},
        )
        card = build_confirmation_card(request_data)
        teams_result = post_card(card, context={"request_id": request_data["request_id"], "step": "intake"})
        write_activity(
            "intake",
            "Prepared O360 confirmation card",
            {"request_id": request_data["request_id"], "teams_result": teams_result},
        )
        return JSONResponse(
            {
                "ok": True,
                "request_id": request_data["request_id"],
                "pending": request_data,
                "confirmation_card": card,
                "teams_result": teams_result,
            }
        )
    except Exception as exc:
        write_error(step="intake", error_code=type(exc).__name__, error_message=str(exc), payload=payload)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/o360/confirm")
def confirm(request: O360ConfirmRequest) -> JSONResponse:
    payload = request.model_dump()
    pending = get_pending_request(request.request_id)
    if pending is None:
        raise HTTPException(status_code=404, detail=f"Pending request {request.request_id} was not found.")

    request_data = merge_confirmation(pending.get("data") or {}, payload)
    missing = validate_for_create(request_data)
    if missing:
        detail = f"Missing required fields: {', '.join(missing)}"
        post_card(build_failure_card("O360 Ticket Not Created", detail), context={"request_id": request.request_id})
        return JSONResponse({"ok": False, "request_id": request.request_id, "missing_fields": missing}, status_code=400)

    try:
        result = create_ticket_from_data(request_data)
        complete_request(request.request_id, result)
        append_history("confirm", "success", f"Created O360 ticket {result['ticket_id']}", result)
        post_card(build_success_card(result), context={"request_id": request.request_id, "step": "confirm"})
        return JSONResponse({"ok": True, **result})
    except (JiraConfigError, JiraApiError, ValueError) as exc:
        write_error(
            step="confirm",
            error_code=type(exc).__name__,
            error_message=str(exc),
            payload=payload,
            request_id=request.request_id,
        )
        post_card(
            build_failure_card("O360 Ticket Creation Failed", str(exc)),
            context={"request_id": request.request_id, "step": "confirm"},
        )
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/o360/create")
def create(request: O360CreateRequest) -> JSONResponse:
    request_data = {
        "request_id": "direct-create",
        "requester": {},
        "teams": {},
        "fields": request.model_dump(),
        "attachments": [],
        "enrichment": {},
        "warnings": [],
    }
    missing = validate_for_create(request_data)
    if missing:
        return JSONResponse({"ok": False, "missing_fields": missing}, status_code=400)
    try:
        result = create_ticket_from_data(request_data)
        write_activity("direct_create", "Created direct O360 ticket", result)
        return JSONResponse({"ok": True, **result})
    except (JiraConfigError, JiraApiError, ValueError) as exc:
        write_error(step="direct_create", error_code=type(exc).__name__, error_message=str(exc), payload=request.model_dump())
        raise HTTPException(status_code=500, detail=str(exc)) from exc


def create_ticket_from_data(request_data: dict[str, Any]) -> dict[str, Any]:
    jira_payload = build_jira_payload(request_data)
    issue = JiraClient().create_issue(jira_payload)
    ticket_id = issue["key"]
    result = {
        "ticket_id": ticket_id,
        "ticket_url": ticket_url(ticket_id),
        "summary": jira_payload["summary"],
        "created": True,
        "mock": bool(issue.get("mock")),
    }
    return result
