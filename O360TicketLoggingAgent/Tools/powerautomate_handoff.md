# Power Automate Handoff

## Intake Flow

Recommended flow name:

```text
O360 Teams Ticket Intake
```

Recommended trigger:

- Teams: when a new channel message is added, filtered for `@o360ticket`.

Actions:

1. Collect message text, sender, channel, conversation, and message id.
2. For each attachment, fetch file content and base64 encode it.
3. POST the payload to `/o360/intake`.
4. Post `confirmation_card` returned by the agent to Teams, unless the agent is configured with `POWER_AUTOMATE_WEBHOOK_URL` and posts it itself.

## Confirmation Flow

Recommended flow name:

```text
O360 Ticket Confirmation Callback
```

Actions:

1. Receive Adaptive Card submit payload.
2. POST the submit data to `/o360/confirm`.
3. If response is successful, post ticket URL to Teams.
4. If response fails, post the error message and keep the original request available for retry.

## Notes

- HTTP `202` or `200` from Power Automate only confirms the flow accepted the handoff. Final delivery must be checked in Teams or Power Automate run history.
- Keep this flow separate from existing Contract Logging and Jira Ticket notification flows.
