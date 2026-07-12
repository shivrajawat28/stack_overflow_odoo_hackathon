"""Department-level ESG management foundation."""

from __future__ import annotations

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from ..services.department_service import EsgDepartmentService
from ..services.scoring_service import EsgScoringService


class EsgDepartmentProfile(models.Model):
    """Stores ESG ownership and score rollups for one HR department."""

    _name = "esg.department.profile"
    _description = "ESG Department Profile"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "sequence, department_id"

    name = fields.Char(compute="_compute_name", store=True, readonly=True)
    sequence = fields.Integer(default=10)
    state = fields.Selection(
        selection=[
            ("draft", "Draft"),
            ("active", "Active"),
            ("paused", "Paused"),
            ("archived", "Archived"),
        ],
        default="draft",
        required=True,
        tracking=True,
    )
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    department_id = fields.Many2one(
        "hr.department",
        string="Department",
        required=True,
        index=True,
        tracking=True,
    )
    department_code = fields.Char(
        related="department_id.complete_name",
        string="Department Path",
        readonly=True,
    )
    manager_user_id = fields.Many2one(
        "res.users",
        string="ESG Manager",
        tracking=True,
        domain="[('share', '=', False)]",
        help="User responsible for ESG operations for this department.",
    )
    owner_user_id = fields.Many2one(
        "res.users",
        string="ESG Owner",
        tracking=True,
        domain="[('share', '=', False)]",
        help="Business owner accountable for ESG performance for this department.",
    )
    responsible_user_ids = fields.Many2many(
        "res.users",
        "esg_department_profile_responsible_rel",
        "profile_id",
        "user_id",
        string="ESG Contributors",
        domain="[('share', '=', False)]",
        help="Users who contribute ESG data for this department.",
    )
    auditor_user_ids = fields.Many2many(
        "res.users",
        "esg_department_profile_auditor_rel",
        "profile_id",
        "user_id",
        string="Assigned Auditors",
        domain="[('share', '=', False)]",
    )
    employee_count = fields.Integer(
        compute="_compute_employee_count",
        string="Employees",
        help="Number of employees currently assigned to the HR department.",
    )
    target_score = fields.Float(
        default=75.0,
        tracking=True,
        help="Target overall ESG score for this department.",
    )
    environmental_score = fields.Float(
        default=0.0,
        tracking=True,
        help="Normalized environmental score from 0 to 100.",
    )
    social_score = fields.Float(
        default=0.0,
        tracking=True,
        help="Normalized social score from 0 to 100.",
    )
    governance_score = fields.Float(
        default=0.0,
        tracking=True,
        help="Normalized governance score from 0 to 100.",
    )
    overall_score = fields.Float(
        compute="_compute_overall_score",
        store=True,
        tracking=True,
        help="Weighted ESG score from 0 to 100.",
    )
    score_gap = fields.Float(
        compute="_compute_score_gap",
        store=True,
        help="Difference between target score and current overall score.",
    )
    performance_band = fields.Selection(
        selection=[
            ("excellent", "Excellent"),
            ("good", "Good"),
            ("attention", "Needs Attention"),
            ("critical", "Critical"),
        ],
        compute="_compute_performance_band",
        store=True,
    )
    total_carbon_emissions = fields.Float(
        string="Carbon Emissions",
        default=0.0,
        help="Department carbon rollup in kgCO2e. Environmental module will update this field.",
    )
    carbon_emission_unit = fields.Selection(
        selection=[("kgco2e", "kgCO2e"), ("tco2e", "tCO2e")],
        default="kgco2e",
        required=True,
    )
    active_environmental_goal_count = fields.Integer(
        default=0,
        help="Rollup placeholder for active environmental goals.",
    )
    csr_activity_count = fields.Integer(
        string="CSR Activities",
        default=0,
        help="Rollup placeholder for department CSR activities.",
    )
    training_completion_rate = fields.Float(
        default=0.0,
        help="Rollup placeholder for department training completion percentage.",
    )
    open_compliance_issue_count = fields.Integer(
        default=0,
        help="Rollup placeholder for open governance compliance issues.",
    )
    last_rollup_at = fields.Datetime(readonly=True)
    notes = fields.Html()
    active = fields.Boolean(default=True)

    _sql_constraints = [
        (
            "department_company_unique",
            "unique(department_id, company_id)",
            "An ESG profile already exists for this department and company.",
        ),
        (
            "environmental_score_range",
            "check(environmental_score >= 0 and environmental_score <= 100)",
            "Environmental score must be between 0 and 100.",
        ),
        (
            "social_score_range",
            "check(social_score >= 0 and social_score <= 100)",
            "Social score must be between 0 and 100.",
        ),
        (
            "governance_score_range",
            "check(governance_score >= 0 and governance_score <= 100)",
            "Governance score must be between 0 and 100.",
        ),
        (
            "target_score_range",
            "check(target_score >= 0 and target_score <= 100)",
            "Target score must be between 0 and 100.",
        ),
        (
            "training_completion_rate_range",
            "check(training_completion_rate >= 0 and training_completion_rate <= 100)",
            "Training completion rate must be between 0 and 100.",
        ),
        (
            "rollups_non_negative",
            "check(total_carbon_emissions >= 0 and active_environmental_goal_count >= 0 and csr_activity_count >= 0 and open_compliance_issue_count >= 0)",
            "Department rollup values cannot be negative.",
        ),
    ]

    @api.depends("department_id", "company_id")
    def _compute_name(self) -> None:
        for profile in self:
            profile.name = (
                f"{profile.department_id.name} ESG Profile"
                if profile.department_id
                else "ESG Department Profile"
            )

    @api.depends("environmental_score", "social_score", "governance_score")
    def _compute_overall_score(self) -> None:
        scoring_service = EsgScoringService(self.env)
        for profile in self:
            profile.overall_score = scoring_service.compute_overall_score(
                environmental_score=profile.environmental_score,
                social_score=profile.social_score,
                governance_score=profile.governance_score,
            )

    @api.depends("target_score", "overall_score")
    def _compute_score_gap(self) -> None:
        for profile in self:
            profile.score_gap = round(max(profile.target_score - profile.overall_score, 0), 2)

    @api.depends("overall_score")
    def _compute_performance_band(self) -> None:
        for profile in self:
            if profile.overall_score >= 85:
                profile.performance_band = "excellent"
            elif profile.overall_score >= 70:
                profile.performance_band = "good"
            elif profile.overall_score >= 50:
                profile.performance_band = "attention"
            else:
                profile.performance_band = "critical"

    def _compute_employee_count(self) -> None:
        employee_model = self.env["hr.employee"].sudo()
        for profile in self:
            profile.employee_count = employee_model.search_count(
                [("department_id", "=", profile.department_id.id)]
            )

    @api.constrains(
        "environmental_score",
        "social_score",
        "governance_score",
        "target_score",
        "training_completion_rate",
    )
    def _check_score_ranges(self) -> None:
        for profile in self:
            scores = (
                profile.environmental_score,
                profile.social_score,
                profile.governance_score,
                profile.target_score,
                profile.training_completion_rate,
            )
            if any(score < 0 or score > 100 for score in scores):
                raise ValidationError("ESG percentages must be between 0 and 100.")

    @api.constrains(
        "total_carbon_emissions",
        "active_environmental_goal_count",
        "csr_activity_count",
        "open_compliance_issue_count",
    )
    def _check_rollups_non_negative(self) -> None:
        for profile in self:
            values = (
                profile.total_carbon_emissions,
                profile.active_environmental_goal_count,
                profile.csr_activity_count,
                profile.open_compliance_issue_count,
            )
            if any(value < 0 for value in values):
                raise ValidationError("Department rollup values cannot be negative.")

    @api.constrains("company_id", "department_id", "manager_user_id", "owner_user_id")
    def _check_company_consistency(self) -> None:
        for profile in self:
            if profile.department_id.company_id and profile.department_id.company_id != profile.company_id:
                raise ValidationError(_("Department and ESG profile company must match."))
            for user in profile.manager_user_id | profile.owner_user_id:
                if profile.company_id not in user.company_ids:
                    raise ValidationError(_("ESG owner and manager must belong to the profile company."))

    @api.model_create_multi
    def create(self, vals_list):
        profiles = super().create(vals_list)
        profiles._sync_department_scope_to_users()
        return profiles

    def write(self, vals):
        result = super().write(vals)
        if {
            "department_id",
            "manager_user_id",
            "owner_user_id",
            "responsible_user_ids",
            "auditor_user_ids",
        } & set(vals):
            self._sync_department_scope_to_users()
        return result

    def action_recompute_overall_score(self) -> bool:
        """Recompute score fields for selected records."""
        self._compute_overall_score()
        return True

    def action_activate(self) -> None:
        """Activate selected ESG department profiles."""
        self.write({"state": "active"})

    def action_pause(self) -> None:
        """Pause selected ESG department profiles."""
        self.write({"state": "paused"})

    def action_archive_profile(self) -> None:
        """Archive selected ESG department profiles without deleting history."""
        self.write({"state": "archived", "active": False})

    def action_refresh_rollups(self) -> bool:
        """Refresh rollup timestamp and recompute score fields.

        Feature modules will override or extend this behavior through services
        once their source tables exist.
        """
        self.write({"last_rollup_at": fields.Datetime.now()})
        self.action_recompute_overall_score()
        return True

    def action_view_hr_department(self):
        """Open the related HR department."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Department"),
            "res_model": "hr.department",
            "res_id": self.department_id.id,
            "view_mode": "form",
        }

    def get_department_dashboard_summary(self) -> dict:
        """Return structured summary data for dashboard consumers."""
        self.ensure_one()
        return EsgDepartmentService(self.env).build_profile_summary(self)

    def _sync_department_scope_to_users(self) -> None:
        """Ensure ESG owners and contributors can access their department profile."""
        for profile in self:
            users = (
                profile.manager_user_id
                | profile.owner_user_id
                | profile.responsible_user_ids
                | profile.auditor_user_ids
            )
            if not users or not profile.department_id:
                continue
            users.sudo().write({"ecosphere_department_ids": [(4, profile.department_id.id)]})
