"""Reusable validators for ESG modules."""

from __future__ import annotations

from odoo.exceptions import ValidationError


def ensure_percentage(value: float, label: str) -> None:
    """Validate that a numeric value is a percentage between 0 and 100."""
    if value < 0 or value > 100:
        raise ValidationError(f"{label} must be between 0 and 100.")


def ensure_non_negative(value: float, label: str) -> None:
    """Validate that a numeric value is zero or positive."""
    if value < 0:
        raise ValidationError(f"{label} cannot be negative.")
