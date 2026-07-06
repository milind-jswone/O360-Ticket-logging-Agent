# Jira Field Mapping

## Default Jira Contract

- Project key: `O360`
- Issue type: `Support` through `JIRA_TASK_ISSUE_TYPE=Support`
- Request type: `Order support` as the v1 business default
- Priority: `P1`, `P2`, `P3`, `P4` mapped to Jira priority names

## Required Runtime Variables

```text
JIRA_DOMAIN=jswone.atlassian.net
JIRA_EMAIL=<configured outside git>
JIRA_API_TOKEN=<configured outside git>
JIRA_PROJECT_KEY=O360
JIRA_TASK_ISSUE_TYPE=Support
```

## Optional O360 Fields

When the exact Jira custom field IDs are confirmed, configure them through:

```text
JIRA_REQUEST_TYPE_FIELD_ID=
JIRA_REQUEST_TYPE_VALUE=
JIRA_CUSTOM_FIELDS_JSON={}
```

Do not hardcode custom field IDs until they are verified from Jira metadata or a controlled ticket creation test.
