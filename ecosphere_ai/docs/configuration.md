# EcoSphere AI Configuration

## AI Provider Secrets

EcoSphere AI never stores API keys in source code. Configure provider secrets
through environment variables before starting the Odoo server.

```bash
export MISTRAL_API_KEY="your-mistral-key"
export HUGGINGFACE_API_KEY="your-huggingface-key"
```

For local development, copy `.env.example` to `.env` and load it with your
deployment tooling. Odoo itself does not automatically load `.env` files unless
your server process or container entrypoint does so.

## Score Weights

The default ESG score weights are:

- Environmental: 40
- Social: 30
- Governance: 30

Administrators can change these values from EcoSphere AI settings. The values
must add up to 100.
