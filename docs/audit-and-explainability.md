# Audit and Explainability

## Goals

v0.9 makes memory actions explainable.

Main capabilities:

- promotion decision logs
- retrieval traces
- review queue analytics
- automation run history
- alert dedupe windows
- alert escalation rules

## Promotion Decision Logs

Every candidate decision should be explainable:

- applied
- queued for review
- skipped by type filter
- blocked by confidence threshold
- applied from review approval

Each decision log should capture:

- candidate id
- candidate type
- text
- confidence
- decision
- reason
- target node if applied

## Retrieval Traces

Every retrieval call can create a retrieval trace:

- namespace
- project_id
- query_text
- filters
- result ranking
- score breakdown
- selected items

This makes it possible to answer:

- why did this memory appear?
- why did this other memory not appear?
- which score component mattered most?

## Review Analytics

Review analytics summarize:

- pending count
- approved/rejected totals
- average pending age
- age buckets
- candidate types
- reasons

## Automation History

Each automation run stores:

- job id
- job type
- namespace
- project_id
- started_at
- finished_at
- status
- summary payload

## Alert Policies

Alert policies define:

- dedupe window in minutes
- escalation threshold in hours
- escalated severity
