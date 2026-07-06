# Teams Intake Notes

## V1 Command

Use:

```text
@o360ticket <request details>
```

The message may include contract number, sales order number, PO number, customer, plant, division, issue summary, impact, and requested action. Documents can be attached and forwarded by Power Automate as base64 content.

## Expected Power Automate Payload

```json
{
  "text": "@o360ticket Contract: 00123456 PO: PO-7788 issue details...",
  "sender_name": "User Name",
  "sender_email": "user@jsw.in",
  "channel_name": "O360 Ticket Logging",
  "conversation_id": "teams conversation id",
  "message_id": "teams message id",
  "attachments": [
    {
      "file_name": "supporting-file.pdf",
      "file_content_base64": "..."
    }
  ]
}
```

## Confirmation

Power Automate should post card submit data to `/o360/confirm`. The minimum required fields are `request_id`, `summary`, and `description`.
