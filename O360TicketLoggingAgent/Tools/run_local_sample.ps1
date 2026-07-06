$ErrorActionPreference = "Stop"

Push-Location $PSScriptRoot
try {
    if (-not $env:JIRA_MOCK_CREATE) {
        $env:JIRA_MOCK_CREATE = "true"
    }

    $payload = @{
        text = "@o360ticket Contract: 00123456 PO: PO-7788 Customer: ABC Steel Plant: 1007 Impact: Sales order is blocked Requested Action: Please check O360 order support"
        sender_name = "Local Tester"
        sender_email = "local.tester@jsw.in"
        channel_name = "O360 Ticket Logging"
        attachments = @()
    } | ConvertTo-Json -Depth 10

    $intake = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/o360/intake" -ContentType "application/json" -Body $payload
    $confirm = @{
        request_id = $intake.request_id
        summary = $intake.pending.fields.summary
        description = $intake.pending.fields.description
        priority = $intake.pending.fields.priority
        requested_action = $intake.pending.fields.requested_action
    } | ConvertTo-Json -Depth 10

    Invoke-RestMethod -Method Post -Uri "http://localhost:8000/o360/confirm" -ContentType "application/json" -Body $confirm
}
finally {
    Pop-Location
}
