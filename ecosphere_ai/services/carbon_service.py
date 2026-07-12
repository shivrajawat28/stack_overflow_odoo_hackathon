"""Carbon calculation and environmental rollup services."""

from __future__ import annotations

from datetime import date
from typing import Any


class CarbonCalculationService:
    """Centralizes carbon math and department environmental rollups."""

    def __init__(self, env: Any) -> None:
        self.env = env

    @staticmethod
    def compute_emissions_kgco2e(quantity: float, factor_value: float) -> float:
        """Return emissions in kgCO2e for a quantity and emission factor."""
        return round(max(quantity, 0.0) * max(factor_value, 0.0), 6)

    def refresh_department_environmental_rollups(self, profile: Any) -> None:
        """Recompute environmental rollups on a department profile."""
        confirmed_domain = [
            ("department_profile_id", "=", profile.id),
            ("state", "=", "confirmed"),
        ]
        transaction_model = self.env["esg.carbon.transaction"].sudo()
        goal_model = self.env["esg.environment.goal"].sudo()

        transaction_data = transaction_model.read_group(
            confirmed_domain,
            ["emissions_kgco2e:sum"],
            [],
        )
        emissions = transaction_data[0]["emissions_kgco2e"] if transaction_data else 0.0
        active_goals = goal_model.search_count(
            [
                ("department_profile_id", "=", profile.id),
                ("state", "in", ["approved", "in_progress"]),
            ]
        )
        environmental_score = self.compute_environmental_score(profile, emissions)
        profile.sudo().write(
            {
                "total_carbon_emissions": round(emissions, 6),
                "carbon_emission_unit": "kgco2e",
                "active_environmental_goal_count": active_goals,
                "environmental_score": environmental_score,
            }
        )

    def compute_environmental_score(self, profile: Any, emissions_kgco2e: float) -> float:
        """Compute a conservative environmental score for department rollups."""
        goals = self.env["esg.environment.goal"].sudo().search(
            [
                ("department_profile_id", "=", profile.id),
                ("state", "in", ["approved", "in_progress", "achieved"]),
            ]
        )
        if goals:
            return round(sum(goals.mapped("progress_percent")) / len(goals), 2)
        if emissions_kgco2e <= 0:
            return 100.0
        return max(0.0, round(100.0 - min(emissions_kgco2e / 1000.0, 100.0), 2))

    def upsert_monthly_summary(self, profile: Any, period_start: date, period_end: date) -> Any:
        """Create or update a department carbon summary for a period."""
        summary_model = self.env["esg.department.carbon.summary"].sudo()
        summary = summary_model.search(
            [
                ("department_profile_id", "=", profile.id),
                ("period_start", "=", period_start),
                ("period_end", "=", period_end),
            ],
            limit=1,
        )
        if not summary:
            summary = summary_model.create(
                {
                    "department_profile_id": profile.id,
                    "company_id": profile.company_id.id,
                    "period_start": period_start,
                    "period_end": period_end,
                }
            )
        summary.action_recompute()
        return summary
