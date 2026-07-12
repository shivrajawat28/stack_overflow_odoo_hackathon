# Governance Module

Phase 5 adds governance management.

## Core Records

- `esg.policy`: policy library with versioning and publication workflow.
- `esg.policy.acknowledgement`: employee acknowledgement tracking.
- `esg.audit`: internal, external, supplier, or regulatory audits.
- `esg.compliance.issue`: compliance findings with ownership and remediation.

## Rollups

Governance records update the department ESG profile:

- `open_compliance_issue_count`
- `governance_score`

The governance score uses policy acknowledgement rate, completed audit score,
and penalties for unresolved compliance issues.
