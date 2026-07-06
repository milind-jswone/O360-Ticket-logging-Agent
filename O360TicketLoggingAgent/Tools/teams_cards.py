from __future__ import annotations

from typing import Any


def build_confirmation_card(request_data: dict[str, Any]) -> dict[str, Any]:
    fields = request_data.get("fields") or {}
    request_id = request_data.get("request_id", "")
    facts = [
        ("Request ID", request_id),
        ("Request Type", fields.get("request_type")),
        ("Priority", fields.get("priority")),
        ("Contract", fields.get("contract_number")),
        ("Sales Order", fields.get("sales_order_number")),
        ("PO", fields.get("po_number")),
        ("Customer", fields.get("customer") or fields.get("customer_code")),
        ("Plant", fields.get("plant")),
        ("Division", fields.get("division")),
    ]
    return {
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "type": "AdaptiveCard",
        "version": "1.4",
        "body": [
            {
                "type": "TextBlock",
                "text": "Confirm O360 Ticket",
                "weight": "Bolder",
                "size": "Medium",
                "color": "Accent",
            },
            {
                "type": "Input.Text",
                "id": "summary",
                "label": "Summary",
                "value": fields.get("summary") or "",
                "isRequired": True,
                "errorMessage": "Summary is required.",
            },
            {
                "type": "Input.Text",
                "id": "description",
                "label": "Description",
                "value": fields.get("description") or "",
                "isMultiline": True,
                "isRequired": True,
                "errorMessage": "Description is required.",
            },
            {
                "type": "Input.ChoiceSet",
                "id": "priority",
                "label": "Priority",
                "value": fields.get("priority") or "P3",
                "choices": [
                    {"title": "P2 - High", "value": "P2"},
                    {"title": "P3 - Medium", "value": "P3"},
                    {"title": "P4 - Low", "value": "P4"},
                    {"title": "P1 - Highest", "value": "P1"},
                ],
            },
            {
                "type": "FactSet",
                "facts": [{"title": title, "value": value or "-"} for title, value in facts],
            },
            {
                "type": "Input.Text",
                "id": "requested_action",
                "label": "Requested Action",
                "value": fields.get("requested_action") or "",
            },
            {
                "type": "Input.Text",
                "id": "request_id",
                "value": request_id,
                "isVisible": False,
            },
        ],
        "actions": [
            {
                "type": "Action.Submit",
                "title": "Create O360 Ticket",
                "data": {
                    "action": "o360_confirm",
                    "request_id": request_id,
                },
            }
        ],
    }


def build_success_card(ticket: dict[str, Any]) -> dict[str, Any]:
    return {
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "type": "AdaptiveCard",
        "version": "1.4",
        "body": [
            {
                "type": "TextBlock",
                "text": "O360 Ticket Created",
                "weight": "Bolder",
                "size": "Medium",
                "color": "Good",
            },
            {
                "type": "TextBlock",
                "text": f"{ticket.get('ticket_id') or ticket.get('key') or '-'}",
                "weight": "Bolder",
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": ticket.get("summary") or "",
                "wrap": True,
            },
        ],
        "actions": [
            {
                "type": "Action.OpenUrl",
                "title": "Open Jira Ticket",
                "url": ticket.get("ticket_url") or ticket.get("url") or "https://jswone.atlassian.net",
            }
        ],
    }


def build_failure_card(title: str, detail: str) -> dict[str, Any]:
    return {
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "type": "AdaptiveCard",
        "version": "1.4",
        "body": [
            {
                "type": "TextBlock",
                "text": title,
                "weight": "Bolder",
                "size": "Medium",
                "color": "Attention",
            },
            {
                "type": "TextBlock",
                "text": detail,
                "wrap": True,
            },
        ],
    }
