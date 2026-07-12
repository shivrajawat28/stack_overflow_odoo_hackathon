"""HR department extensions for EcoSphere AI."""

from __future__ import annotations

from odoo import _, fields, models


class HrDepartment(models.Model):
    """Connects standard HR departments with ESG management profiles."""

    _inherit = "hr.department"

    ecosphere_profile_ids = fields.One2many(
        "esg.department.profile",
        "department_id",
        string="ESG Profiles",
        readonly=True,
    )
    ecosphere_profile_count = fields.Integer(
        compute="_compute_ecosphere_profile_count",
        string="ESG Profiles",
    )
    ecosphere_overall_score = fields.Float(
        compute="_compute_ecosphere_scores",
        string="ESG Score",
    )
    ecosphere_performance_band = fields.Selection(
        selection=[
            ("excellent", "Excellent"),
            ("good", "Good"),
            ("attention", "Needs Attention"),
            ("critical", "Critical"),
        ],
        compute="_compute_ecosphere_scores",
        string="ESG Performance",
    )

    def _compute_ecosphere_profile_count(self) -> None:
        for department in self:
            department.ecosphere_profile_count = len(department.ecosphere_profile_ids)

    def _compute_ecosphere_scores(self) -> None:
        for department in self:
            active_profile = department.ecosphere_profile_ids.filtered(
                lambda profile: profile.active and profile.company_id == department.company_id
            )[:1]
            department.ecosphere_overall_score = active_profile.overall_score if active_profile else 0.0
            department.ecosphere_performance_band = (
                active_profile.performance_band if active_profile else False
            )

    def action_open_ecosphere_profiles(self):
        """Open ESG profiles for this HR department."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("ESG Department Profiles"),
            "res_model": "esg.department.profile",
            "view_mode": "list,form",
            "domain": [("department_id", "=", self.id)],
            "context": {
                "default_department_id": self.id,
                "default_company_id": self.company_id.id or self.env.company.id,
            },
        }

    def action_create_ecosphere_profile(self):
        """Create or open the department ESG profile for the current company."""
        self.ensure_one()
        company = self.company_id or self.env.company
        profile = self.env["esg.department.profile"].search(
            [("department_id", "=", self.id), ("company_id", "=", company.id)],
            limit=1,
        )
        if not profile:
            profile = self.env["esg.department.profile"].create(
                {
                    "department_id": self.id,
                    "company_id": company.id,
                    "manager_user_id": self.manager_id.user_id.id,
                }
            )
        return {
            "type": "ir.actions.act_window",
            "name": _("ESG Department Profile"),
            "res_model": "esg.department.profile",
            "res_id": profile.id,
            "view_mode": "form",
        }
