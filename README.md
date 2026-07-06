# O360 Logging Agent

O360 Ticket Logging Agent accepts Microsoft Teams requests, extracts ticket details from message text and optional documents, enriches read-only context from Salesforce and ERP when identifiers are present, and creates an O360 Jira ticket after user confirmation.

## Current Capabilities

- Accepts Teams/Power Automate JSON intake at `/o360/intake`.
- Parses command-style messages such as `@o360ticket <details>`.
- Accepts optional base64 text, JSON, CSV, PDF, and common document attachments.
- Builds a Teams Adaptive Card for confirmation.
- Creates O360 Jira tickets through Jira Cloud REST API.
- Supports mock Jira mode for local confirmation tests.
- Maintains local activity logs, error logs, and structured memory.

## Local Run

```powershell
cd O360TicketLoggingAgent\Tools
python -m pip install -r requirements.txt
uvicorn webhook_listener:app --host 0.0.0.0 --port 8000
```

Health check:

```text
GET http://localhost:8000/health
```

Main endpoints:

- `POST /o360/intake` with Teams/Power Automate request JSON.
- `POST /o360/confirm` with confirmation-card fields.
- `POST /o360/create` for controlled direct ticket creation.

## Jira Configuration

Create `O360TicketLoggingAgent/Tools/.env` locally or set Cloud Run environment variables:

```text
JIRA_DOMAIN=jswone.atlassian.net
JIRA_EMAIL=your.email@jsw.in
JIRA_API_TOKEN=replace-with-api-token
JIRA_PROJECT_KEY=O360
JIRA_TASK_ISSUE_TYPE=Support
```

Do not commit `.env` or token values.

## Local Mock Test

Use mock mode before creating real tickets:

```powershell
$env:JIRA_MOCK_CREATE="true"
.\O360TicketLoggingAgent\Tools\run_local_sample.ps1
```

## Cloud Run

This repo includes a standalone `Dockerfile` and `cloudbuild.yaml`. Recommended service name:

```text
o360-ticket-logging-agent
```

Recommended region:

```text
asia-south1
```
