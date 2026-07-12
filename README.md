# EcoSphere AI

EcoSphere AI is an Odoo 18 custom addon for enterprise ESG management.

## Phase 0 Scope

This foundation phase provides:

- Odoo addon manifest and enterprise folder structure.
- Base ESG security groups.
- Shared department ESG profile model.
- AI, scoring, and notification configuration settings.
- Reusable scoring and notification services.
- Shared configuration and validation utilities.
- Base menus and configuration views.
- Initial tests for score computation and core model constraints.

Feature-specific modules are intentionally deferred to later phases.

## Environment Variables

AI provider keys must be configured outside source code:

```bash
export MISTRAL_API_KEY="..."
export HUGGINGFACE_API_KEY="..."
```

The addon only checks whether a key exists. It does not store API keys in the database.

See `docs/configuration.md` for local development and deployment notes.
# stack_overflow_odoo_hackathon
