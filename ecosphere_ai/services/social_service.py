"""Social impact rollup services for EcoSphere AI."""

from __future__ import annotations

from typing import Any


class SocialImpactService:
    """Computes department social metrics from CSR and training records."""

    def __init__(self, env: Any) -> None:
        self.env = env

    def refresh_department_social_rollups(self, profile: Any) -> None:
        """Update social rollups on one department ESG profile."""
        activity_model = self.env["esg.csr.activity"].sudo()
        completion_model = self.env["esg.training.completion"].sudo()

        csr_count = activity_model.search_count(
            [
                ("department_profile_id", "=", profile.id),
                ("state", "in", ["approved", "in_progress", "done"]),
            ]
        )
        completions = completion_model.search(
            [("department_profile_id", "=", profile.id)]
        )
        completion_rate = self._compute_average_completion_rate(completions)
        social_score = self.compute_social_score(csr_count, completion_rate)
        profile.sudo().write(
            {
                "csr_activity_count": csr_count,
                "training_completion_rate": completion_rate,
                "social_score": social_score,
            }
        )

    @staticmethod
    def compute_social_score(csr_activity_count: int, training_completion_rate: float) -> float:
        """Return a normalized social score using CSR and training signals."""
        csr_score = min(csr_activity_count * 10.0, 100.0)
        score = (csr_score * 0.4) + (training_completion_rate * 0.6)
        return round(max(0.0, min(100.0, score)), 2)

    @staticmethod
    def _compute_average_completion_rate(completions: Any) -> float:
        if not completions:
            return 0.0
        return round(sum(completions.mapped("completion_percent")) / len(completions), 2)
