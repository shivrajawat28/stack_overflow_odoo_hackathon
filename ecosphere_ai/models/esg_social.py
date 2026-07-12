"""Social responsibility models for EcoSphere AI."""

from __future__ import annotations

from datetime import date

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from ..services.social_service import SocialImpactService


class EsgCsrActivity(models.Model):
    """Corporate social responsibility activity."""

    _name = "esg.csr.activity"
    _description = "ESG CSR Activity"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date_start desc, id desc"

    name = fields.Char(required=True, tracking=True)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    department_profile_id = fields.Many2one(
        "esg.department.profile",
        required=True,
        index=True,
        ondelete="cascade",
        tracking=True,
    )
    department_id = fields.Many2one(
        related="department_profile_id.department_id",
        store=True,
        readonly=True,
    )
    activity_type = fields.Selection(
        selection=[
            ("volunteering", "Volunteering"),
            ("donation", "Donation"),
            ("community", "Community Program"),
            ("wellbeing", "Employee Wellbeing"),
            ("diversity", "Diversity & Inclusion"),
            ("other", "Other"),
        ],
        required=True,
        default="volunteering",
        tracking=True,
    )
    date_start = fields.Date(required=True, default=fields.Date.context_today)
    date_end = fields.Date()
    owner_user_id = fields.Many2one(
        "res.users",
        default=lambda self: self.env.user,
        domain="[('share', '=', False)]",
        tracking=True,
    )
    target_participant_count = fields.Integer(default=0)
    approved_participation_count = fields.Integer(
        compute="_compute_participation_metrics",
        store=True,
    )
    total_hours = fields.Float(
        compute="_compute_participation_metrics",
        store=True,
    )
    impact_score = fields.Float(
        compute="_compute_participation_metrics",
        store=True,
    )
    participation_ids = fields.One2many(
        "esg.csr.participation",
        "activity_id",
        string="Participations",
    )
    state = fields.Selection(
        selection=[
            ("draft", "Draft"),
            ("approved", "Approved"),
            ("in_progress", "In Progress"),
            ("done", "Done"),
            ("cancelled", "Cancelled"),
        ],
        default="draft",
        required=True,
        tracking=True,
    )
    description = fields.Html()

    _sql_constraints = [
        ("target_participant_non_negative", "check(target_participant_count >= 0)", "Target participants cannot be negative."),
    ]

    @api.depends("participation_ids.state", "participation_ids.hours")
    def _compute_participation_metrics(self) -> None:
        for activity in self:
            approved = activity.participation_ids.filtered(lambda item: item.state == "approved")
            activity.approved_participation_count = len(approved)
            activity.total_hours = round(sum(approved.mapped("hours")), 2)
            activity.impact_score = min(
                100.0,
                round(activity.approved_participation_count * 5.0 + activity.total_hours, 2),
            )

    @api.constrains("date_start", "date_end")
    def _check_dates(self) -> None:
        for activity in self:
            if activity.date_end and activity.date_end < activity.date_start:
                raise ValidationError(_("CSR activity end date must be after start date."))

    @api.constrains("company_id", "department_profile_id")
    def _check_company_consistency(self) -> None:
        for activity in self:
            if activity.department_profile_id.company_id != activity.company_id:
                raise ValidationError(_("CSR activity company must match the department profile company."))

    @api.model_create_multi
    def create(self, vals_list):
        activities = super().create(vals_list)
        activities.mapped("department_profile_id")._refresh_social_rollups()
        return activities

    def write(self, vals):
        profiles = self.mapped("department_profile_id")
        result = super().write(vals)
        (profiles | self.mapped("department_profile_id"))._refresh_social_rollups()
        return result

    def unlink(self):
        profiles = self.mapped("department_profile_id")
        result = super().unlink()
        profiles._refresh_social_rollups()
        return result

    def action_approve(self) -> None:
        self.write({"state": "approved"})

    def action_start(self) -> None:
        self.write({"state": "in_progress"})

    def action_done(self) -> None:
        self.write({"state": "done"})

    def action_cancel(self) -> None:
        self.write({"state": "cancelled"})


class EsgCsrParticipation(models.Model):
    """Employee participation in a CSR activity."""

    _name = "esg.csr.participation"
    _description = "ESG CSR Participation"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "participation_date desc, id desc"

    name = fields.Char(compute="_compute_name", store=True)
    company_id = fields.Many2one(
        "res.company",
        related="activity_id.company_id",
        store=True,
        readonly=True,
    )
    activity_id = fields.Many2one(
        "esg.csr.activity",
        required=True,
        index=True,
        ondelete="cascade",
        tracking=True,
    )
    department_profile_id = fields.Many2one(
        related="activity_id.department_profile_id",
        store=True,
        readonly=True,
    )
    employee_id = fields.Many2one(
        "hr.employee",
        required=True,
        tracking=True,
    )
    user_id = fields.Many2one(
        related="employee_id.user_id",
        store=True,
        readonly=True,
    )
    participation_date = fields.Date(required=True, default=fields.Date.context_today)
    hours = fields.Float(default=0.0, tracking=True)
    proof_attachment_ids = fields.Many2many(
        "ir.attachment",
        "esg_csr_participation_attachment_rel",
        "participation_id",
        "attachment_id",
        string="Proof Uploads",
    )
    state = fields.Selection(
        selection=[
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
        default="draft",
        required=True,
        tracking=True,
    )
    reviewer_user_id = fields.Many2one(
        "res.users",
        domain="[('share', '=', False)]",
    )
    review_note = fields.Text()

    _sql_constraints = [
        ("hours_non_negative", "check(hours >= 0)", "CSR participation hours cannot be negative."),
        (
            "employee_activity_unique",
            "unique(activity_id, employee_id)",
            "This employee already has a participation record for the activity.",
        ),
    ]

    @api.depends("activity_id", "employee_id")
    def _compute_name(self) -> None:
        for participation in self:
            employee = participation.employee_id.name or ""
            activity = participation.activity_id.name or ""
            participation.name = f"{employee} - {activity}"

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records.mapped("department_profile_id")._refresh_social_rollups()
        return records

    def write(self, vals):
        profiles = self.mapped("department_profile_id")
        result = super().write(vals)
        (profiles | self.mapped("department_profile_id"))._refresh_social_rollups()
        return result

    def unlink(self):
        profiles = self.mapped("department_profile_id")
        result = super().unlink()
        profiles._refresh_social_rollups()
        return result

    def action_submit(self) -> None:
        self.write({"state": "submitted"})

    def action_approve(self) -> None:
        self.write({"state": "approved", "reviewer_user_id": self.env.user.id})

    def action_reject(self) -> None:
        self.write({"state": "rejected", "reviewer_user_id": self.env.user.id})


class EsgTrainingProgram(models.Model):
    """Social or ESG training program."""

    _name = "esg.training.program"
    _description = "ESG Training Program"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"

    name = fields.Char(required=True, tracking=True)
    company_id = fields.Many2one("res.company", default=lambda self: self.env.company)
    category = fields.Selection(
        selection=[
            ("esg_awareness", "ESG Awareness"),
            ("ethics", "Ethics"),
            ("safety", "Safety"),
            ("diversity", "Diversity & Inclusion"),
            ("sustainability", "Sustainability"),
            ("other", "Other"),
        ],
        default="esg_awareness",
        required=True,
    )
    duration_hours = fields.Float(default=1.0)
    active = fields.Boolean(default=True)
    description = fields.Html()

    _sql_constraints = [
        ("duration_non_negative", "check(duration_hours >= 0)", "Training duration cannot be negative."),
    ]


class EsgTrainingCompletion(models.Model):
    """Employee training completion tracking."""

    _name = "esg.training.completion"
    _description = "ESG Training Completion"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "completion_date desc, id desc"

    name = fields.Char(compute="_compute_name", store=True)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    department_profile_id = fields.Many2one(
        "esg.department.profile",
        required=True,
        index=True,
        ondelete="cascade",
    )
    program_id = fields.Many2one(
        "esg.training.program",
        required=True,
        ondelete="restrict",
    )
    employee_id = fields.Many2one("hr.employee", required=True)
    completion_date = fields.Date()
    completion_percent = fields.Float(default=0.0, tracking=True)
    state = fields.Selection(
        selection=[
            ("not_started", "Not Started"),
            ("in_progress", "In Progress"),
            ("completed", "Completed"),
            ("expired", "Expired"),
        ],
        default="not_started",
        required=True,
        tracking=True,
    )
    certificate_attachment_ids = fields.Many2many(
        "ir.attachment",
        "esg_training_completion_attachment_rel",
        "completion_id",
        "attachment_id",
        string="Certificates",
    )

    _sql_constraints = [
        (
            "program_employee_unique",
            "unique(program_id, employee_id)",
            "This employee already has a completion record for the training program.",
        ),
        (
            "completion_percent_range",
            "check(completion_percent >= 0 and completion_percent <= 100)",
            "Completion percent must be between 0 and 100.",
        ),
    ]

    @api.depends("program_id", "employee_id")
    def _compute_name(self) -> None:
        for completion in self:
            employee = completion.employee_id.name or ""
            program = completion.program_id.name or ""
            completion.name = f"{employee} - {program}"

    @api.constrains("completion_percent")
    def _check_completion_percent(self) -> None:
        for completion in self:
            if completion.completion_percent < 0 or completion.completion_percent > 100:
                raise ValidationError(_("Completion percent must be between 0 and 100."))

    @api.constrains("company_id", "department_profile_id", "program_id")
    def _check_company_consistency(self) -> None:
        for completion in self:
            if completion.department_profile_id.company_id != completion.company_id:
                raise ValidationError(_("Training completion company must match the department profile company."))
            if completion.program_id.company_id and completion.program_id.company_id != completion.company_id:
                raise ValidationError(_("Training program company must match the completion company."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("state") == "completed" and not vals.get("completion_date"):
                vals["completion_date"] = date.today()
            if vals.get("state") == "completed":
                vals["completion_percent"] = 100.0
        completions = super().create(vals_list)
        completions.mapped("department_profile_id")._refresh_social_rollups()
        return completions

    def write(self, vals):
        if vals.get("state") == "completed":
            vals = dict(vals)
            vals.setdefault("completion_percent", 100.0)
            vals.setdefault("completion_date", date.today())
        profiles = self.mapped("department_profile_id")
        result = super().write(vals)
        (profiles | self.mapped("department_profile_id"))._refresh_social_rollups()
        return result

    def action_start(self) -> None:
        self.write({"state": "in_progress"})

    def action_mark_completed(self) -> None:
        self.write({"state": "completed"})


class EsgDepartmentProfile(models.Model):
    """Social rollup helpers on department profiles."""

    _inherit = "esg.department.profile"

    csr_activity_ids = fields.One2many(
        "esg.csr.activity",
        "department_profile_id",
        string="CSR Activities",
    )
    training_completion_ids = fields.One2many(
        "esg.training.completion",
        "department_profile_id",
        string="Training Completions",
    )

    def _refresh_social_rollups(self) -> None:
        service = SocialImpactService(self.env)
        for profile in self:
            service.refresh_department_social_rollups(profile)

    def action_refresh_rollups(self) -> bool:
        result = super().action_refresh_rollups()
        self._refresh_social_rollups()
        return result
