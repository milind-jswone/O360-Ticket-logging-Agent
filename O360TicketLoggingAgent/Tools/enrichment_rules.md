# Enrichment Rules

## V1 Policy

- Salesforce and ERP enrichment must be read-only.
- Lookup runs only when the Teams request includes explicit identifiers.
- No broad search from partial customer text in v1.
- Missing enrichment must not block ticket creation.
- Enrichment output is appended to the Jira description for operator context.

## Identifiers

Salesforce lookup may use:

- `contract_number`
- `sales_order_number`
- `po_number`
- `customer_code`

ERP lookup may use:

- `sales_order_number`
- `po_number`
- `customer_code`

## Pending Discovery

- Salesforce portal/API path for O360-relevant order fields.
- ERP endpoint or browser flow for order/customer fields.
- Exact normalized fields that should be written into Jira custom fields.
