# Social Module

Phase 4 adds CSR and training management.

## Core Records

- `esg.csr.activity`: department CSR initiatives.
- `esg.csr.participation`: employee participation with proof uploads and approval.
- `esg.training.program`: reusable training catalog.
- `esg.training.completion`: employee training status and certificates.

## Rollups

Social records update the department ESG profile:

- `csr_activity_count`
- `training_completion_rate`
- `social_score`

Approved CSR activities and training completion rates drive the department
social score.
