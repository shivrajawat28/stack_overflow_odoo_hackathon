"""Reusable ESG scoring service."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class EsgScoreWeights:
    """Normalized score weights used to compute the overall ESG score."""

    environmental: float
    social: float
    governance: float


class EsgScoringService:
    """Centralizes ESG score calculations used across modules."""

    DEFAULT_WEIGHTS = EsgScoreWeights(
        environmental=40.0,
        social=30.0,
        governance=30.0,
    )

    def __init__(self, env: Any) -> None:
        self.env = env

    def compute_overall_score(
        self,
        *,
        environmental_score: float,
        social_score: float,
        governance_score: float,
    ) -> float:
        """Return a weighted ESG score rounded to two decimals."""
        weights = self.get_weights()
        weighted_score = (
            environmental_score * weights.environmental
            + social_score * weights.social
            + governance_score * weights.governance
        ) / 100.0
        return round(self._clamp_score(weighted_score), 2)

    def get_weights(self) -> EsgScoreWeights:
        """Read ESG score weights from system parameters."""
        params = self.env["ir.config_parameter"].sudo()
        environmental = self._get_float_param(
            params,
            "ecosphere_ai.environmental_weight",
            self.DEFAULT_WEIGHTS.environmental,
        )
        social = self._get_float_param(
            params,
            "ecosphere_ai.social_weight",
            self.DEFAULT_WEIGHTS.social,
        )
        governance = self._get_float_param(
            params,
            "ecosphere_ai.governance_weight",
            self.DEFAULT_WEIGHTS.governance,
        )
        total = environmental + social + governance
        if total <= 0:
            return self.DEFAULT_WEIGHTS
        return EsgScoreWeights(
            environmental=environmental * 100 / total,
            social=social * 100 / total,
            governance=governance * 100 / total,
        )

    @staticmethod
    def _get_float_param(params: Any, key: str, default: float) -> float:
        raw_value = params.get_param(key, default)
        try:
            return float(raw_value)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _clamp_score(score: float) -> float:
        return max(0.0, min(100.0, score))
