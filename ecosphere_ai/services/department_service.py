"""Department management services for EcoSphere AI."""

from __future__ import annotations

from typing import Any


class EsgDepartmentService:
    """Builds reusable department summaries for dashboards and reports."""

    def __init__(self, env: Any) -> None:
        self.env = env

    def build_profile_summary(self, profile: Any) -> dict:
        """Return a stable, serializable summary for one department profile."""
        return {
            "id": profile.id,
            "name": profile.name,
            "department_id": profile.department_id.id,
            "department_name": profile.department_id.display_name,
            "company_id": profile.company_id.id,
            "company_name": profile.company_id.display_name,
            "state": profile.state,
            "manager": profile.manager_user_id.display_name,
            "owner": profile.owner_user_id.display_name,
            "scores": {
                "environmental": profile.environmental_score,
                "social": profile.social_score,
                "governance": profile.governance_score,
                "overall": profile.overall_score,
                "target": profile.target_score,
                "gap": profile.score_gap,
                "band": profile.performance_band,
            },
            "rollups": {
                "employee_count": profile.employee_count,
                "carbon_emissions": profile.total_carbon_emissions,
                "carbon_unit": profile.carbon_emission_unit,
                "environmental_goals": profile.active_environmental_goal_count,
                "csr_activities": profile.csr_activity_count,
                "training_completion_rate": profile.training_completion_rate,
                "open_compliance_issues": profile.open_compliance_issue_count,
                "last_rollup_at": profile.last_rollup_at.isoformat()
                if profile.last_rollup_at
                else None,
            },
        }
