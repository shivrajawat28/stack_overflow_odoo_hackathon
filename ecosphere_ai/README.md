# EcoSphere AI

EcoSphere AI is an Odoo 18 custom addon for enterprise ESG management.

## Current Scope

Phase 0 and Phase 1 provide:

- Odoo addon manifest and enterprise folder structure.
- Base ESG security groups and role inheritance.
- Department-scoped RBAC metadata on users.
- Shared department ESG profile model with ownership, score targets, operational rollups, and HR department integration.
- Environmental management for emission factors, carbon transactions, carbon summaries, and environmental goals.
- Social management for CSR activities, proof-backed participation, approval workflows, and training completion.
- Governance management for policies, acknowledgements, audits, and compliance issues.
- AI, scoring, and notification configuration settings.
- Reusable scoring and notification services.
- Shared configuration and validation utilities.
- Base menus and configuration views.
- Initial tests for score computation, model constraints, and RBAC.

Feature-specific Environmental, Social, Governance, AI, Dashboard, and Reports
logic is intentionally deferred to later phases.

## Environment Variables

AI provider keys must be configured outside source code:

```bash
export MISTRAL_API_KEY="..."
export HUGGINGFACE_API_KEY="..."
```

The addon only checks whether a key exists. It does not store API keys in the database.

See `docs/configuration.md`, `docs/security.md`, `docs/environmental.md`,
`docs/social.md`, and `docs/governance.md`
for setup and module notes.
