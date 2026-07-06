# O360 Ticket Logging Agent

## Purpose

This agent receives O360 ticket requests from Microsoft Teams, extracts useful details from message text and optional documents, performs read-only enrichment from Salesforce and ERP when identifiers are available, asks the user to confirm the final ticket details, and creates an O360 Jira ticket.

The structure follows the same maintainable pattern as the TC Agent and Contract/SO agents: a living markdown notebook, local logs, local memory, and a dedicated tools folder. Every rule, error, fix, and Jira field decision should be recorded here so the agent improves over time.

## Current Scope

- Accept command-style Teams requests using `@o360ticket`.
- Accept optional Teams-uploaded document content through Power Automate.
- Extract possible contract number, SO number, PO number, customer, plant, division, issue summary, impact, and requested action.
- Enrich only by explicit identifiers provided by the user.
- Build a confirmation Adaptive Card before Jira creation.
- Create Jira project `O360` issue type `Support` by default.
- Store pending and completed requests in `Memory/memory.json`.

## Folder Structure

```text
O360TicketLoggingAgent/
  O360TicketLoggingAgent.md
  Logs/
    activity.log
    error.log
  Memory/
    memory.json
  Tools/
    .env.example
    requirements.txt
    webhook_listener.py
    jira_client.py
    ticket_builder.py
    teams_cards.py
    notify_teams.py
    memory_store.py
    salesforce_lookup.py
    erp_lookup.py
    document_parser.py
    run_local_sample.ps1
    teams_intake_notes.md
    jira_field_mapping.md
    enrichment_rules.md
    powerautomate_handoff.md
  Samples/
    README.md
  Output/
    README.md
```

## Planned Workflow

1. User posts `@o360ticket <details>` in Teams and optionally attaches documents.
2. Power Automate forwards message metadata, message text, and attachment content to `/o360/intake`.
3. The agent extracts identifiers and ticket fields.
4. Salesforce and ERP lookup modules enrich only from explicit identifiers.
5. The agent stores a pending request and posts a confirmation Adaptive Card.
6. User confirms or edits fields in Teams.
7. Power Automate posts confirmation data to `/o360/confirm`.
8. The agent creates a Jira O360 ticket, stores the ticket key and URL, and posts a Teams result card.

## Logging Rules

- `Logs/activity.log` records successful runs and important run milestones.
- `Logs/error.log` records failures as JSON lines.
- `Memory/memory.json` stores pending requests, completed tickets, known field mapping notes, and enrichment lessons.
- This markdown file stores human-readable workflow decisions and implementation notes.

## Change Log

### 2026-07-06

- Created initial O360 Ticket Logging Agent scaffold.
- Added FastAPI endpoints for health, intake, confirmation, and direct create.
- Added Jira client using the existing SO/Contract Jira environment variable contract.
- Added mock Jira mode for safe local confirmation testing.
- Added placeholder read-only Salesforce and ERP enrichment interfaces.

## Open Questions

- Confirm exact Jira request type/custom field IDs required by O360 for Order support.
- Confirm final Teams command/channel and Power Automate trigger payload shape.
- Record Salesforce lookup steps and field mapping for contract/SO enrichment.
- Record ERP lookup steps and field mapping for SO/customer/order enrichment.
