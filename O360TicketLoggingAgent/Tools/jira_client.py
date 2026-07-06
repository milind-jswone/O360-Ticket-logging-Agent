from __future__ import annotations

import json
import os
from typing import Any

import requests
from dotenv import load_dotenv
from pathlib import Path


load_dotenv(Path(__file__).with_name(".env"))
load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class JiraConfigError(Exception):
    pass


class JiraApiError(Exception):
    pass


def priority_name(priority: str) -> str:
    mapping = {
        "P1": "Highest",
        "P2": "High",
        "P3": "Medium",
        "P4": "Low",
    }
    return mapping.get(str(priority or "P3").upper(), "Medium")


def issue_type_name(issue_type: str) -> str:
    mapping = {
        "TASK": os.getenv("JIRA_TASK_ISSUE_TYPE", "Support"),
        "STORY": os.getenv("JIRA_STORY_ISSUE_TYPE", "New Feature"),
        "ESCALATION": os.getenv("JIRA_ESCALATION_ISSUE_TYPE", "Developer escalation"),
    }
    return mapping.get(str(issue_type or "Task").upper(), issue_type or "Support")


def adf_doc(text: str) -> dict[str, Any]:
    lines = str(text or "").splitlines() or [""]
    return {
        "type": "doc",
        "version": 1,
        "content": [
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": line}] if line else [],
            }
            for line in lines
        ],
    }


class JiraClient:
    def __init__(self) -> None:
        self.mock_create = os.getenv("JIRA_MOCK_CREATE", "false").strip().lower() == "true"
        domain = os.getenv("JIRA_DOMAIN", "").strip()
        email = os.getenv("JIRA_EMAIL", "").strip()
        token = os.getenv("JIRA_API_TOKEN", "").strip()

        if domain.startswith("http://") or domain.startswith("https://"):
            self.base_url = domain.rstrip("/")
        elif domain:
            self.base_url = f"https://{domain.rstrip('/')}"
        else:
            self.base_url = "https://jswone.atlassian.net"

        if self.mock_create:
            self.session = None
            return

        if not domain or not email or not token:
            raise JiraConfigError("Set JIRA_DOMAIN, JIRA_EMAIL, and JIRA_API_TOKEN before using Jira tools.")

        self.session = requests.Session()
        self.session.auth = requests.auth.HTTPBasicAuth(email, token)
        self.session.headers.update({"Accept": "application/json", "Content-Type": "application/json"})

    def create_issue(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.mock_create:
            return {
                "key": "O360-MOCK",
                "self": f"{self.base_url}/rest/api/3/issue/O360-MOCK",
                "mock": True,
            }

        project_key = os.getenv("JIRA_PROJECT_KEY", "O360").strip() or "O360"
        fields: dict[str, Any] = {
            "project": {"key": project_key},
            "issuetype": {"name": issue_type_name(payload.get("issue_type", "Task"))},
            "summary": payload["summary"],
            "description": adf_doc(payload["description"]),
            "priority": {"name": priority_name(payload.get("priority", "P3"))},
            "labels": payload.get("labels") or ["o360-ticket-logging-agent"],
        }

        request_type_field = os.getenv("JIRA_REQUEST_TYPE_FIELD_ID", "").strip()
        request_type_value = os.getenv("JIRA_REQUEST_TYPE_VALUE", "").strip()
        if request_type_field and request_type_value:
            fields[request_type_field] = request_type_value

        custom_fields_raw = os.getenv("JIRA_CUSTOM_FIELDS_JSON", "").strip()
        if custom_fields_raw:
            try:
                fields.update(json.loads(custom_fields_raw))
            except json.JSONDecodeError as exc:
                raise JiraConfigError("JIRA_CUSTOM_FIELDS_JSON must be valid JSON.") from exc

        response = self.session.request("POST", f"{self.base_url}/rest/api/3/issue", json={"fields": fields}, timeout=30)
        try:
            data = response.json()
        except ValueError:
            data = {"raw": response.text}
        if not response.ok:
            raise JiraApiError(f"Jira returned HTTP {response.status_code}: {json.dumps(data)[:1000]}")
        return data


def ticket_url(ticket_key: str) -> str:
    domain = os.getenv("JIRA_DOMAIN", "jswone.atlassian.net").strip().rstrip("/")
    base_url = domain if domain.startswith("http") else f"https://{domain}"
    return f"{base_url}/browse/{ticket_key}"
