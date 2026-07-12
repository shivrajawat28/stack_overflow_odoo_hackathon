"""Governance rollup services for EcoSphere AI."""

from __future__ import annotations

from typing import Any


class GovernanceService:
    """Computes governance metrics from policies, audits, and issues."""

    def __init__(self, env: Any) -> None:
        self.env = env

    def refresh_department_governance_rollups(self, profile: Any) -> None:
        """Update governance rollups on a department ESG profile."""
        issue_model = self.env["esg.compliance.issue"].sudo()
        acknowledgement_model = self.env["esg.policy.acknowledgement"].sudo()
        audit_model = self.env["esg.audit"].sudo()

        open_issue_count = issue_model.search_count(
            [
                ("department_profile_id", "=", profile.id),
                ("state", "in", ["open", "in_progress", "overdue"]),
            ]
        )
        acknowledgement_rate = self._compute_acknowledgement_rate(
            acknowledgement_model.search([("department_profile_id", "=", profile.id)])
        )
        audit_score = self._compute_audit_score(
            audit_model.search(
                [
                    ("department_profile_id", "=", profile.id),
                    ("state", "in", ["completed", "closed"]),
                ]
            )
        )
        governance_score = self.compute_governance_score(
            open_issue_count=open_issue_count,
            acknowledgement_rate=acknowledgement_rate,
            audit_score=audit_score,
        )
        profile.sudo().write(
            {
                "open_compliance_issue_count": open_issue_count,
                "governance_score": governance_score,
            }
        )

    @staticmethod
    def compute_governance_score(
        *,
        open_issue_count: int,
        acknowledgement_rate: float,
        audit_score: float,
    ) -> float:
        """Return a normalized governance score."""
        issue_penalty = min(open_issue_count * 8.0, 50.0)
        base_score = (acknowledgement_rate * 0.45) + (audit_score * 0.55)
        return round(max(0.0, min(100.0, base_score - issue_penalty)), 2)

    @staticmethod
    def _compute_acknowledgement_rate(acknowledgements: Any) -> float:
        if not acknowledgements:
            return 100.0
        acknowledged = acknowledgements.filtered(lambda record: record.state == "acknowledged")
        return round(len(acknowledged) * 100.0 / len(acknowledgements), 2)

    @staticmethod
    def _compute_audit_score(audits: Any) -> float:
        if not audits:
            return 100.0
        return round(sum(audits.mapped("score")) / len(audits), 2)
