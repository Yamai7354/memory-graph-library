# Automation and Alerts

## Goals

v0.8 adds automation so maintenance, reminders, and drift checks can run on a schedule.

Main capabilities:
- scheduled maintenance runner
- review queue SLA reminders
- duplicate merge policies by label
- namespace drift alerts
- retention exceptions for pinned memory

## Automation job types

### maintenance
Runs graph hygiene:
- decay
- duplicate detection
- duplicate resolution
- retention
- optional health snapshot

### review_sla
Checks the human review queue for old pending items and raises alerts.

### drift_snapshot
Creates a namespace health snapshot and raises alerts if drift passes thresholds.

## Duplicate merge policy

Duplicate handling can differ by label:
- Fact -> soft merge
- Rule -> soft merge
- Insight -> soft merge
- Preference -> soft merge
- MemoryBlock -> ignore by default

## Retention exceptions

Pinned or protected memories can be marked retention-exempt.
Retention jobs skip them even if they are old.
