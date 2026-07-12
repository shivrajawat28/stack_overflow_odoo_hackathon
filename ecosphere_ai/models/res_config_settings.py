"""EcoSphere AI configuration settings."""

from __future__ import annotations

import os

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ResConfigSettings(models.TransientModel):
    """Adds ESG platform settings to Odoo system configuration."""

    _inherit = "res.config.settings"

    ecosphere_ai_enabled = fields.Boolean(
        string="Enable AI Features",
        config_parameter="ecosphere_ai.ai_enabled",
        default=False,
    )
    ecosphere_ai_provider = fields.Selection(
        selection=[
            ("mistral", "Mistral"),
            ("huggingface", "Hugging Face"),
        ],
        string="AI Provider",
        config_parameter="ecosphere_ai.ai_provider",
        default="mistral",
    )
    ecosphere_env_weight = fields.Float(
        string="Environmental Weight",
        config_parameter="ecosphere_ai.environmental_weight",
        default=40.0,
    )
    ecosphere_social_weight = fields.Float(
        string="Social Weight",
        config_parameter="ecosphere_ai.social_weight",
        default=30.0,
    )
    ecosphere_governance_weight = fields.Float(
        string="Governance Weight",
        config_parameter="ecosphere_ai.governance_weight",
        default=30.0,
    )
    ecosphere_notification_email = fields.Boolean(
        string="Enable Email Notifications",
        config_parameter="ecosphere_ai.notification_email",
        default=True,
    )
    ecosphere_notification_in_app = fields.Boolean(
        string="Enable In-App Notifications",
        config_parameter="ecosphere_ai.notification_in_app",
        default=True,
    )
    ecosphere_ai_api_key_configured = fields.Boolean(
        string="AI API Key Configured",
        compute="_compute_ai_api_key_configured",
        readonly=True,
    )

    @api.depends("ecosphere_ai_provider")
    def _compute_ai_api_key_configured(self) -> None:
        for settings in self:
            settings.ecosphere_ai_api_key_configured = bool(
                settings._get_ai_api_key_from_env(settings.ecosphere_ai_provider)
            )

    @api.constrains(
        "ecosphere_env_weight",
        "ecosphere_social_weight",
        "ecosphere_governance_weight",
    )
    def _check_score_weights(self) -> None:
        for settings in self:
            weights = [
                settings.ecosphere_env_weight,
                settings.ecosphere_social_weight,
                settings.ecosphere_governance_weight,
            ]
            if any(weight < 0 for weight in weights):
                raise ValidationError("ESG score weights cannot be negative.")
            if round(sum(weights), 2) != 100.0:
                raise ValidationError("ESG score weights must add up to 100.")

    def set_values(self) -> None:
        self._check_score_weights()
        super().set_values()

    @staticmethod
    def _get_ai_api_key_from_env(provider: str | bool) -> str | None:
        env_var_by_provider = {
            "mistral": "MISTRAL_API_KEY",
            "huggingface": "HUGGINGFACE_API_KEY",
        }
        env_var = env_var_by_provider.get(provider or "")
        return os.getenv(env_var) if env_var else None
