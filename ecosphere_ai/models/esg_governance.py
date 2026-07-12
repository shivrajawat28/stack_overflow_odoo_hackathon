"""Governance management models for EcoSphere AI."""

from __future__ import annotations

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from ..services.governance_service import GovernanceService


class EsgPolicy(models.Model):
    """Governance policy with acknowledgement tracking."""

    _name = "esg.policy"
    _description = "ESG Policy"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name, version desc"

    name = fields.Char(required=True, tracking=True)
    code = fields.Char(required=True, index=True)
    version = fields.Char(required=True, default="1.0", tracking=True)
    company_id = fields.Many2one("res.company", default=lambda self: self.env.company)
    department_profile_id = fields.Many2one(
        "esg.department.profile",
        string="Department Scope",
        ondelete="cascade",
        tracking=True,
    )
    policy_type = fields.Selection(
        selection=[
            ("code_of_conduct", "Code of Conduct"),
            ("anti_corruption", "Anti-Corruption"),
            ("data_privacy", "Data Privacy"),
            ("esg", "ESG"),
            ("health_safety", "Health & Safety"),
            ("other", "Other"),
        ],
        default="esg",
        required=True,
        tracking=True,
    )
    effective_date = fields.Date(required=True, default=fields.Date.context_today)
    review_date = fields.Date()
    owner_user_id = fields.Many2one(
        "res.users",
        default=lambda self: self.env.user,
        domain="[('share', '=', False)]",
    )
    content = fields.Html(required=True)
    state = fields.Selection(
        selection=[
            ("draft", "Draft"),
            ("published", "Published"),
            ("archived", "Archived"),
        ],
        default="draft",
        required=True,
        tracking=True,
    )
    acknowledgement_ids = fields.One2many(
        "esg.policy.acknowledgement",
        "policy_id",
        string="Acknowledgements",
    )
    acknowledgement_rate = fields.Float(
        compute="_compute_acknowledgement_rate",
        store=True,
    )
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("code_version_company_unique", "unique(code, version, company_id)", "Policy code and version must be unique per company."),
    ]

    @api.depends("acknowledgement_ids.state")
    def _compute_acknowledgement_rate(self) -> None:
        for policy in self:
            total = len(policy.acknowledgement_ids)
            if not total:
                policy.acknowledgement_rate = 0.0
                continue
            acknowledged = len(policy.acknowledgement_ids.filtered(lambda item: item.state == "acknowledged"))
            policy.acknowledgement_rate = round(acknowledged * 100.0 / total, 2)

    @api.constrains("effective_date", "review_date")
    def _check_dates(self) -> None:
        for policy in self:
            if policy.review_date and policy.review_date < policy.effective_date:
                raise ValidationError(_("Policy review date must be after effective date."))

    @api.constrains("company_id", "department_profile_id")
    def _check_company_consistency(self) -> None:
        for policy in self:
            if policy.department_profile_id and policy.department_profile_id.company_id != policy.company_id:
                raise ValidationError(_("Policy company must match the department profile company."))

    def action_publish(self) -> None:
        self.write({"state": "published"})

    def action_archive(self) -> None:
        self.write({"state": "archived", "active": False})


class EsgPolicyAcknowledgement(models.Model):
    """Employee acknowledgement of a governance policy."""

    _name = "esg.policy.acknowledgement"
    _description = "ESG Policy Acknowledgement"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "due_date, id desc"

    name = fields.Char(compute="_compute_name", store=True)
    company_id = fields.Many2one(
        "res.company",
        related="policy_id.company_id",
        store=True,
        readonly=True,
    )
    policy_id = fields.Many2one("esg.policy", required=True, ondelete="cascade")
    department_profile_id = fields.Many2one(
        "esg.department.profile",
        required=True,
        index=True,
        ondelete="cascade",
    )
    employee_id = fields.Many2one("hr.employee", required=True)
    user_id = fields.Many2one(related="employee_id.user_id", store=True, readonly=True)
    due_date = fields.Date(required=True)
    acknowledged_at = fields.Datetime(readonly=True)
    state = fields.Selection(
        selection=[
            ("pending", "Pending"),
            ("acknowledged", "Acknowledged"),
            ("overdue", "Overdue"),
        ],
        default="pending",
        required=True,
        tracking=True,
    )

    _sql_constraints = [
        (
            "policy_employee_unique",
            "unique(policy_id, employee_id)",
            "This employee already has an acknowledgement for this policy.",
        ),
    ]

    @api.depends("policy_id", "employee_id")
    def _compute_name(self) -> None:
        for acknowledgement in self:
            employee = acknowledgement.employee_id.name or ""
            policy = acknowledgement.policy_id.name or ""
            acknowledgement.name = f"{employee} - {policy}"

    @api.constrains("policy_id", "department_profile_id")
    def _check_policy_scope(self) -> None:
        for acknowledgement in self:
            policy_profile = acknowledgement.policy_id.department_profile_id
            if policy_profile and policy_profile != acknowledgement.department_profile_id:
                raise ValidationError(_("Acknowledgement department must match the scoped policy department."))

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records.mapped("department_profile_id")._refresh_governance_rollups()
        return records

    def write(self, vals):
        profiles = self.mapped("department_profile_id")
        result = super().write(vals)
        (profiles | self.mapped("department_profile_id"))._refresh_governance_rollups()
        return result

    def unlink(self):
        profiles = self.mapped("department_profile_id")
        result = super().unlink()
        profiles._refresh_governance_rollups()
        return result

    def action_acknowledge(self) -> None:
        self.write({"state": "acknowledged", "acknowledged_at": fields.Datetime.now()})

    def action_mark_overdue(self) -> None:
        self.filtered(lambda item: item.state == "pending").write({"state": "overdue"})


class EsgAudit(models.Model):
    """Governance audit for a department."""

    _name = "esg.audit"
    _description = "ESG Audit"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "audit_date desc, id desc"

    name = fields.Char(required=True, tracking=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    department_profile_id = fields.Many2one(
        "esg.department.profile",
        required=True,
        index=True,
        ondelete="cascade",
    )
    audit_type = fields.Selection(
        selection=[
            ("internal", "Internal"),
            ("external", "External"),
            ("supplier", "Supplier"),
            ("regulatory", "Regulatory"),
        ],
        default="internal",
        required=True,
        tracking=True,
    )
    auditor_user_id = fields.Many2one(
        "res.users",
        default=lambda self: self.env.user,
        domain="[('share', '=', False)]",
    )
    audit_date = fields.Date(required=True, default=fields.Date.context_today)
    score = fields.Float(default=100.0, tracking=True)
    finding_summary = fields.Html()
    issue_ids = fields.One2many("esg.compliance.issue", "audit_id", string="Compliance Issues")
    state = fields.Selection(
        selection=[
            ("planned", "Planned"),
            ("in_progress", "In Progress"),
            ("completed", "Completed"),
            ("closed", "Closed"),
            ("cancelled", "Cancelled"),
        ],
        default="planned",
        required=True,
        tracking=True,
    )

    _sql_constraints = [
        ("audit_score_range", "check(score >= 0 and score <= 100)", "Audit score must be between 0 and 100."),
    ]

    @api.constrains("company_id", "department_profile_id")
    def _check_company_consistency(self) -> None:
        for audit in self:
            if audit.department_profile_id.company_id != audit.company_id:
                raise ValidationError(_("Audit company must match the department profile company."))

    @api.constrains("score")
    def _check_score(self) -> None:
        for audit in self:
            if audit.score < 0 or audit.score > 100:
                raise ValidationError(_("Audit score must be between 0 and 100."))

    @api.model_create_multi
    def create(self, vals_list):
        audits = super().create(vals_list)
        audits.mapped("department_profile_id")._refresh_governance_rollups()
        return audits

    def write(self, vals):
        profiles = self.mapped("department_profile_id")
        result = super().write(vals)
        (profiles | self.mapped("department_profile_id"))._refresh_governance_rollups()
        return result

    def action_start(self) -> None:
        self.write({"state": "in_progress"})

    def action_complete(self) -> None:
        self.write({"state": "completed"})

    def action_close(self) -> None:
        self.write({"state": "closed"})


class EsgComplianceIssue(models.Model):
    """Compliance finding or governance issue."""

    _name = "esg.compliance.issue"
    _description = "ESG Compliance Issue"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "severity desc, due_date, id desc"

    name = fields.Char(required=True, tracking=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    department_profile_id = fields.Many2one(
        "esg.department.profile",
        required=True,
        index=True,
        ondelete="cascade",
    )
    audit_id = fields.Many2one("esg.audit", ondelete="set null")
    policy_id = fields.Many2one("esg.policy", ondelete="set null")
    severity = fields.Selection(
        selection=[
            ("low", "Low"),
            ("medium", "Medium"),
            ("high", "High"),
            ("critical", "Critical"),
        ],
        default="medium",
        required=True,
        tracking=True,
    )
    owner_user_id = fields.Many2one(
        "res.users",
        default=lambda self: self.env.user,
        domain="[('share', '=', False)]",
        tracking=True,
    )
    due_date = fields.Date(required=True)
    closed_date = fields.Date(readonly=True)
    description = fields.Html()
    corrective_action = fields.Html()
    state = fields.Selection(
        selection=[
            ("open", "Open"),
            ("in_progress", "In Progress"),
            ("overdue", "Overdue"),
            ("resolved", "Resolved"),
            ("closed", "Closed"),
            ("cancelled", "Cancelled"),
        ],
        default="open",
        required=True,
        tracking=True,
    )

    @api.constrains("company_id", "department_profile_id", "audit_id", "policy_id")
    def _check_company_consistency(self) -> None:
        for issue in self:
            if issue.department_profile_id.company_id != issue.company_id:
                raise ValidationError(_("Compliance issue company must match the department profile company."))
            if issue.audit_id and issue.audit_id.company_id != issue.company_id:
                raise ValidationError(_("Audit company must match the compliance issue company."))
            if issue.policy_id and issue.policy_id.company_id != issue.company_id:
                raise ValidationError(_("Policy company must match the compliance issue company."))

    @api.model_create_multi
    def create(self, vals_list):
        issues = super().create(vals_list)
        issues.mapped("department_profile_id")._refresh_governance_rollups()
        return issues

    def write(self, vals):
        profiles = self.mapped("department_profile_id")
        result = super().write(vals)
        (profiles | self.mapped("department_profile_id"))._refresh_governance_rollups()
        return result

    def unlink(self):
        profiles = self.mapped("department_profile_id")
        result = super().unlink()
        profiles._refresh_governance_rollups()
        return result

    def action_start(self) -> None:
        self.write({"state": "in_progress"})

    def action_mark_overdue(self) -> None:
        self.filtered(lambda issue: issue.state in ["open", "in_progress"]).write({"state": "overdue"})

    def action_resolve(self) -> None:
        self.write({"state": "resolved"})

    def action_close(self) -> None:
        self.write({"state": "closed", "closed_date": fields.Date.context_today(self)})


class EsgDepartmentProfile(models.Model):
    """Governance rollup helpers on department profiles."""

    _inherit = "esg.department.profile"

    policy_acknowledgement_ids = fields.One2many(
        "esg.policy.acknowledgement",
        "department_profile_id",
        string="Policy Acknowledgements",
    )
    audit_ids = fields.One2many("esg.audit", "department_profile_id", string="Audits")
    compliance_issue_ids = fields.One2many(
        "esg.compliance.issue",
        "department_profile_id",
        string="Compliance Issues",
    )

    def _refresh_governance_rollups(self) -> None:
        service = GovernanceService(self.env)
        for profile in self:
            service.refresh_department_governance_rollups(profile)

    def action_refresh_rollups(self) -> bool:
        result = super().action_refresh_rollups()
        self._refresh_governance_rollups()
        return result
