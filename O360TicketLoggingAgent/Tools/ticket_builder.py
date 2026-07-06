from __future__ import annotations

import hashlib
import re
from typing import Any

from document_parser import extract_attachment_text
from erp_lookup import enrich_from_erp
from salesforce_lookup import enrich_from_salesforce


COMMAND_PATTERN = re.compile(r"@?o360ticket\b", re.IGNORECASE)
CONTRACT_PATTERN = re.compile(r"\b(?:contract|cn|contract no\.?)\s*[:#-]?\s*(\d{7,9})\b", re.IGNORECASE)
SO_PATTERN = re.compile(r"\b(?:so|sales order|sales order no\.?)\s*[:#-]?\s*(\d{6,12})\b", re.IGNORECASE)
PO_PATTERN = re.compile(r"\b(?:po|purchase order|po no\.?)\s*[:#-]?\s*([A-Z0-9][A-Z0-9_./-]{2,40})", re.IGNORECASE)
CUSTOMER_PATTERN = re.compile(r"\b(?:customer|sold to|sold-to)\s*[:#-]?\s*([A-Z0-9][A-Z0-9 .&/-]{2,80})", re.IGNORECASE)
PLANT_PATTERN = re.compile(r"\b(?:plant|ship plant|supply plant)\s*[:#-]?\s*([A-Z0-9][A-Z0-9 .&/-]{1,60})", re.IGNORECASE)
DIVISION_PATTERN = re.compile(r"\b(?:division|product)\s*[:#-]?\s*([A-Z0-9][A-Z0-9 .&/-]{1,40})", re.IGNORECASE)
KNOWN_LABELS = [
    "contract",
    "cn",
    "contract no",
    "so",
    "sales order",
    "sales order no",
    "po",
    "purchase order",
    "po no",
    "customer",
    "sold to",
    "sold-to",
    "plant",
    "ship plant",
    "supply plant",
    "division",
    "product",
    "impact",
    "requested action",
    "action",
]


def build_intake_request(payload: dict[str, Any]) -> dict[str, Any]:
    message_text = extract_message_text(payload)
    clean_text = COMMAND_PATTERN.sub("", message_text).strip()
    attachments = extract_attachment_text(payload.get("attachments"))
    attachment_text = "\n\n".join(item["text"] for item in attachments if item.get("text"))
    combined_text = "\n\n".join(part for part in (clean_text, attachment_text) if part)

    fields = extract_ticket_fields(combined_text)
    fields["summary"] = fields.get("summary") or summarize_text(clean_text or attachment_text)
    fields["description"] = combined_text or clean_text or "O360 ticket requested from Teams."
    fields["request_type"] = fields.get("request_type") or "Order support"
    fields["priority"] = fields.get("priority") or infer_priority(combined_text)
    fields["issue_type"] = fields.get("issue_type") or "Task"

    requester = extract_requester(payload)
    request_id = make_request_id(message_text, requester, combined_text)
    enrichment = {
        "salesforce": enrich_from_salesforce(fields),
        "erp": enrich_from_erp(fields),
    }

    return {
        "request_id": request_id,
        "requester": requester,
        "teams": {
            "channel_name": payload.get("channel_name") or payload.get("channelName") or "",
            "conversation_id": payload.get("conversation_id") or payload.get("conversationId") or "",
            "message_id": payload.get("message_id") or payload.get("messageId") or "",
        },
        "source_text": message_text,
        "fields": fields,
        "attachments": attachments,
        "enrichment": enrichment,
        "warnings": validation_warnings(fields),
    }


def build_jira_payload(data: dict[str, Any]) -> dict[str, Any]:
    fields = dict(data.get("fields") or {})
    summary = str(fields.get("summary") or "O360 support request").strip()[:255]
    description = build_description(data)
    labels = ["o360-ticket-logging-agent"]
    if fields.get("request_type"):
        labels.append(slug_label(fields["request_type"]))
    return {
        "summary": summary,
        "description": description,
        "priority": fields.get("priority") or "P3",
        "issue_type": fields.get("issue_type") or "Task",
        "labels": labels,
    }


def merge_confirmation(pending_data: dict[str, Any], confirmation: dict[str, Any]) -> dict[str, Any]:
    merged = dict(pending_data)
    fields = dict(merged.get("fields") or {})
    for key in (
        "summary",
        "description",
        "priority",
        "request_type",
        "issue_type",
        "contract_number",
        "sales_order_number",
        "po_number",
        "customer",
        "customer_code",
        "plant",
        "division",
        "impact",
        "requested_action",
    ):
        value = confirmation.get(key)
        if value is not None and str(value).strip():
            fields[key] = str(value).strip()
    merged["fields"] = fields
    return merged


def validate_for_create(data: dict[str, Any]) -> list[str]:
    fields = data.get("fields") or {}
    missing = []
    if not str(fields.get("summary") or "").strip():
        missing.append("summary")
    if not str(fields.get("description") or "").strip():
        missing.append("description")
    return missing


def extract_ticket_fields(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    patterns = {"contract_number": CONTRACT_PATTERN, "sales_order_number": SO_PATTERN, "po_number": PO_PATTERN}
    for key, pattern in patterns.items():
        match = pattern.search(text or "")
        if match:
            fields[key] = match.group(1).strip(" .,-")
    fields["customer"] = extract_named_value(text, "customer", "sold to", "sold-to")
    fields["plant"] = extract_named_value(text, "plant", "ship plant", "supply plant")
    fields["division"] = extract_named_value(text, "division", "product")
    fields["impact"] = extract_named_value(text, "impact")
    fields["requested_action"] = extract_named_value(text, "requested action") or extract_named_value(text, "action")
    return {key: value for key, value in fields.items() if value}


def extract_named_value(text: str, *labels: str) -> str:
    text = str(text or "")
    if not text:
        return ""
    other_labels = [label for label in KNOWN_LABELS if label not in set(labels)]
    lookahead = "|".join(re.escape(label) for label in sorted(other_labels, key=len, reverse=True))
    for label in sorted(labels, key=len, reverse=True):
        pattern = re.compile(
            rf"\b{re.escape(label)}\s*[:#-]?\s*(.+?)(?=\s+\b(?:{lookahead})\s*[:#-]?|$)",
            re.IGNORECASE | re.DOTALL,
        )
        match = pattern.search(text)
        if match:
            return " ".join(match.group(1).split()).strip(" .,-")[:300]
    return ""


def extract_message_text(payload: dict[str, Any]) -> str:
    for key in ("text", "message_text", "messageText", "body", "content"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return re.sub(r"<[^>]+>", " ", value).strip()
    message = payload.get("message")
    if isinstance(message, dict):
        for key in ("text", "body", "content"):
            value = message.get(key)
            if isinstance(value, str) and value.strip():
                return re.sub(r"<[^>]+>", " ", value).strip()
    return ""


def extract_requester(payload: dict[str, Any]) -> dict[str, str]:
    sender = payload.get("from") if isinstance(payload.get("from"), dict) else {}
    user = payload.get("user") if isinstance(payload.get("user"), dict) else {}
    return {
        "name": str(payload.get("sender_name") or sender.get("name") or user.get("name") or "").strip(),
        "email": str(payload.get("sender_email") or sender.get("email") or user.get("email") or "").strip(),
        "id": str(payload.get("sender_id") or sender.get("id") or user.get("id") or "").strip(),
    }


def summarize_text(text: str) -> str:
    text = " ".join(str(text or "").split())
    if not text:
        return "O360 support request"
    return text[:120]


def infer_priority(text: str) -> str:
    lowered = str(text or "").lower()
    if any(word in lowered for word in ("blocked", "production down", "urgent", "cannot create", "failure")):
        return "P2"
    if any(word in lowered for word in ("warning", "minor", "query")):
        return "P4"
    return "P3"


def validation_warnings(fields: dict[str, Any]) -> list[str]:
    warnings = []
    if not any(fields.get(key) for key in ("contract_number", "sales_order_number", "po_number")):
        warnings.append("No contract, SO, or PO identifier detected. Confirmation may need manual identifier entry.")
    if not fields.get("summary"):
        warnings.append("Summary could not be inferred from message text.")
    return warnings


def build_description(data: dict[str, Any]) -> str:
    fields = data.get("fields") or {}
    enrichment = data.get("enrichment") or {}
    attachments = data.get("attachments") or []
    lines = [
        f"Request Type: {fields.get('request_type') or 'Order support'}",
        f"Requester: {(data.get('requester') or {}).get('name') or '-'}",
        f"Requester Email: {(data.get('requester') or {}).get('email') or '-'}",
        f"Contract Number: {fields.get('contract_number') or '-'}",
        f"Sales Order Number: {fields.get('sales_order_number') or '-'}",
        f"PO Number: {fields.get('po_number') or '-'}",
        f"Customer: {fields.get('customer') or fields.get('customer_code') or '-'}",
        f"Plant: {fields.get('plant') or '-'}",
        f"Division: {fields.get('division') or '-'}",
        f"Impact: {fields.get('impact') or '-'}",
        f"Requested Action: {fields.get('requested_action') or '-'}",
        "",
        "User Description:",
        str(fields.get("description") or "").strip(),
        "",
        "Read-only Enrichment:",
        f"Salesforce: {enrichment.get('salesforce', {})}",
        f"ERP: {enrichment.get('erp', {})}",
    ]
    if attachments:
        lines.extend(["", "Attachments Parsed:"])
        for item in attachments:
            lines.append(f"- {item.get('file_name')}: {len(item.get('text') or '')} extracted characters")
    return "\n".join(lines)


def make_request_id(message_text: str, requester: dict[str, str], combined_text: str) -> str:
    raw = "|".join(
        [
            str(message_text or ""),
            str(requester.get("email") or requester.get("id") or requester.get("name") or ""),
            str(combined_text or "")[:2000],
        ]
    )
    return "o360-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def slug_label(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(value or "").lower()).strip("-")
    return slug[:255] or "o360"
