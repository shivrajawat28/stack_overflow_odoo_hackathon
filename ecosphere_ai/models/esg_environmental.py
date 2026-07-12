"""Environmental management models for EcoSphere AI."""

from __future__ import annotations

from datetime import date

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from ..services.carbon_service import CarbonCalculationService


class EsgEmissionFactor(models.Model):
    """Emission factor used to calculate carbon emissions."""

    _name = "esg.emission.factor"
    _description = "ESG Emission Factor"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "category, name"

    name = fields.Char(required=True, tracking=True)
    code = fields.Char(required=True, index=True)
    category = fields.Selection(
        selection=[
            ("electricity", "Electricity"),
            ("fuel", "Fuel"),
            ("travel", "Travel"),
            ("waste", "Waste"),
            ("water", "Water"),
            ("other", "Other"),
        ],
        required=True,
        default="other",
        tracking=True,
    )
    scope = fields.Selection(
        selection=[
            ("scope_1", "Scope 1"),
            ("scope_2", "Scope 2"),
            ("scope_3", "Scope 3"),
        ],
        required=True,
        default="scope_1",
        tracking=True,
    )
    unit = fields.Char(required=True, default="unit")
    factor_value = fields.Float(
        string="kgCO2e per Unit",
        required=True,
        tracking=True,
    )
    source = fields.Char()
    source_url = fields.Char()
    valid_from = fields.Date(required=True, default=fields.Date.context_today)
    valid_to = fields.Date()
    company_id = fields.Many2one("res.company", default=lambda self: self.env.company)
    active = fields.Boolean(default=True)
    notes = fields.Text()

    _sql_constraints = [
        ("code_company_unique", "unique(code, company_id)", "Emission factor code must be unique per company."),
        ("factor_non_negative", "check(factor_value >= 0)", "Emission factor cannot be negative."),
    ]

    @api.constrains("valid_from", "valid_to")
    def _check_validity_dates(self) -> None:
        for factor in self:
            if factor.valid_to and factor.valid_to < factor.valid_from:
                raise ValidationError(_("Valid To must be after Valid From."))


class EsgCarbonTransaction(models.Model):
    """Department carbon activity transaction."""

    _name = "esg.carbon.transaction"
    _description = "ESG Carbon Transaction"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "transaction_date desc, id desc"

    name = fields.Char(default="/", copy=False, readonly=True)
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
        ondelete="restrict",
        tracking=True,
    )
    department_id = fields.Many2one(
        related="department_profile_id.department_id",
        store=True,
        readonly=True,
    )
    transaction_date = fields.Date(
        required=True,
        default=fields.Date.context_today,
        tracking=True,
    )
    activity_type = fields.Selection(
        selection=[
            ("electricity", "Electricity"),
            ("fuel", "Fuel"),
            ("business_travel", "Business Travel"),
            ("commute", "Employee Commute"),
            ("waste", "Waste"),
            ("water", "Water"),
            ("procurement", "Procurement"),
            ("other", "Other"),
        ],
        required=True,
        default="other",
        tracking=True,
    )
    emission_factor_id = fields.Many2one(
        "esg.emission.factor",
        required=True,
        ondelete="restrict",
        tracking=True,
    )
    scope = fields.Selection(related="emission_factor_id.scope", store=True, readonly=True)
    quantity = fields.Float(required=True, default=1.0, tracking=True)
    unit = fields.Char(related="emission_factor_id.unit", readonly=True)
    emissions_kgco2e = fields.Float(
        compute="_compute_emissions",
        store=True,
        readonly=True,
    )
    state = fields.Selection(
        selection=[
            ("draft", "Draft"),
            ("confirmed", "Confirmed"),
            ("cancelled", "Cancelled"),
        ],
        default="draft",
        required=True,
        tracking=True,
    )
    responsible_user_id = fields.Many2one(
        "res.users",
        default=lambda self: self.env.user,
        domain="[('share', '=', False)]",
    )
    evidence_attachment_ids = fields.Many2many(
        "ir.attachment",
        "esg_carbon_transaction_attachment_rel",
        "transaction_id",
        "attachment_id",
        string="Evidence",
    )
    notes = fields.Text()

    _sql_constraints = [
        ("quantity_non_negative", "check(quantity >= 0)", "Quantity cannot be negative."),
        ("emissions_non_negative", "check(emissions_kgco2e >= 0)", "Emissions cannot be negative."),
    ]

    @api.depends("quantity", "emission_factor_id.factor_value")
    def _compute_emissions(self) -> None:
        service = CarbonCalculationService(self.env)
        for transaction in self:
            transaction.emissions_kgco2e = service.compute_emissions_kgco2e(
                transaction.quantity,
                transaction.emission_factor_id.factor_value,
            )

    @api.constrains("company_id", "department_profile_id", "emission_factor_id")
    def _check_company_consistency(self) -> None:
        for transaction in self:
            profile = transaction.department_profile_id
            factor = transaction.emission_factor_id
            if profile.company_id != transaction.company_id:
                raise ValidationError(_("Transaction company must match the department profile company."))
            if factor.company_id and factor.company_id != transaction.company_id:
                raise ValidationError(_("Emission factor company must match the transaction company."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code("esg.carbon.transaction") or "/"
        transactions = super().create(vals_list)
        transactions._refresh_related_rollups()
        return transactions

    def write(self, vals):
        profiles = self.mapped("department_profile_id")
        result = super().write(vals)
        (profiles | self.mapped("department_profile_id"))._refresh_environmental_rollups()
        return result

    def unlink(self):
        profiles = self.mapped("department_profile_id")
        result = super().unlink()
        profiles._refresh_environmental_rollups()
        return result

    def action_confirm(self) -> None:
        self.write({"state": "confirmed"})

    def action_cancel(self) -> None:
        self.write({"state": "cancelled"})

    def action_reset_to_draft(self) -> None:
        self.write({"state": "draft"})

    def _refresh_related_rollups(self) -> None:
        self.mapped("department_profile_id")._refresh_environmental_rollups()


class EsgEnvironmentGoal(models.Model):
    """Environmental target for a department."""

    _name = "esg.environment.goal"
    _description = "ESG Environmental Goal"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date_end, id desc"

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
    goal_type = fields.Selection(
        selection=[
            ("emission_reduction", "Emission Reduction"),
            ("renewable_energy", "Renewable Energy"),
            ("waste_reduction", "Waste Reduction"),
            ("water_saving", "Water Saving"),
            ("custom", "Custom"),
        ],
        required=True,
        default="emission_reduction",
    )
    baseline_value = fields.Float(required=True, default=0.0)
    target_value = fields.Float(required=True, default=0.0)
    current_value = fields.Float(default=0.0, tracking=True)
    unit = fields.Char(required=True, default="kgCO2e")
    date_start = fields.Date(required=True, default=fields.Date.context_today)
    date_end = fields.Date(required=True)
    progress_percent = fields.Float(
        compute="_compute_progress_percent",
        store=True,
    )
    state = fields.Selection(
        selection=[
            ("draft", "Draft"),
            ("approved", "Approved"),
            ("in_progress", "In Progress"),
            ("achieved", "Achieved"),
            ("missed", "Missed"),
            ("cancelled", "Cancelled"),
        ],
        default="draft",
        required=True,
        tracking=True,
    )
    owner_user_id = fields.Many2one(
        "res.users",
        default=lambda self: self.env.user,
        domain="[('share', '=', False)]",
    )
    notes = fields.Html()

    _sql_constraints = [
        ("baseline_non_negative", "check(baseline_value >= 0)", "Baseline cannot be negative."),
        ("target_non_negative", "check(target_value >= 0)", "Target cannot be negative."),
        ("current_non_negative", "check(current_value >= 0)", "Current value cannot be negative."),
    ]

    @api.depends("baseline_value", "target_value", "current_value")
    def _compute_progress_percent(self) -> None:
        for goal in self:
            denominator = abs(goal.baseline_value - goal.target_value)
            if denominator == 0:
                goal.progress_percent = 100.0 if goal.current_value <= goal.target_value else 0.0
                continue
            progress = (goal.baseline_value - goal.current_value) / denominator * 100.0
            if goal.target_value > goal.baseline_value:
                progress = (goal.current_value - goal.baseline_value) / denominator * 100.0
            goal.progress_percent = round(max(0.0, min(100.0, progress)), 2)

    @api.constrains("date_start", "date_end")
    def _check_dates(self) -> None:
        for goal in self:
            if goal.date_end < goal.date_start:
                raise ValidationError(_("Goal end date must be after start date."))

    @api.constrains("company_id", "department_profile_id")
    def _check_company_consistency(self) -> None:
        for goal in self:
            if goal.department_profile_id.company_id != goal.company_id:
                raise ValidationError(_("Goal company must match the department profile company."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("date_end"):
                start = fields.Date.to_date(vals.get("date_start")) if vals.get("date_start") else date.today()
                vals["date_end"] = start + relativedelta(months=12)
        goals = super().create(vals_list)
        goals.mapped("department_profile_id")._refresh_environmental_rollups()
        return goals

    def write(self, vals):
        profiles = self.mapped("department_profile_id")
        result = super().write(vals)
        (profiles | self.mapped("department_profile_id"))._refresh_environmental_rollups()
        return result

    def unlink(self):
        profiles = self.mapped("department_profile_id")
        result = super().unlink()
        profiles._refresh_environmental_rollups()
        return result

    def action_approve(self) -> None:
        self.write({"state": "approved"})

    def action_start(self) -> None:
        self.write({"state": "in_progress"})

    def action_mark_achieved(self) -> None:
        for goal in self:
            goal.write({"state": "achieved", "current_value": goal.target_value})

    def action_cancel(self) -> None:
        self.write({"state": "cancelled"})


class EsgDepartmentCarbonSummary(models.Model):
    """Period carbon rollup for one ESG department profile."""

    _name = "esg.department.carbon.summary"
    _description = "ESG Department Carbon Summary"
    _order = "period_start desc, department_profile_id"

    name = fields.Char(compute="_compute_name", store=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    department_profile_id = fields.Many2one(
        "esg.department.profile",
        required=True,
        index=True,
        ondelete="cascade",
    )
    department_id = fields.Many2one(related="department_profile_id.department_id", store=True)
    period_start = fields.Date(required=True)
    period_end = fields.Date(required=True)
    scope_1_kgco2e = fields.Float(readonly=True)
    scope_2_kgco2e = fields.Float(readonly=True)
    scope_3_kgco2e = fields.Float(readonly=True)
    total_kgco2e = fields.Float(readonly=True)
    transaction_count = fields.Integer(readonly=True)
    last_computed_at = fields.Datetime(readonly=True)

    _sql_constraints = [
        (
            "profile_period_unique",
            "unique(department_profile_id, period_start, period_end)",
            "A carbon summary already exists for this department and period.",
        ),
    ]

    @api.depends("department_profile_id", "period_start", "period_end")
    def _compute_name(self) -> None:
        for summary in self:
            department = summary.department_profile_id.department_id.display_name or ""
            summary.name = (
                f"{department} Carbon Summary ({summary.period_start or ''} - "
                f"{summary.period_end or ''})"
            )

    @api.constrains("period_start", "period_end")
    def _check_period(self) -> None:
        for summary in self:
            if summary.period_end < summary.period_start:
                raise ValidationError(_("Summary period end must be after start."))

    def action_recompute(self) -> bool:
        transaction_model = self.env["esg.carbon.transaction"].sudo()
        for summary in self:
            domain = [
                ("department_profile_id", "=", summary.department_profile_id.id),
                ("state", "=", "confirmed"),
                ("transaction_date", ">=", summary.period_start),
                ("transaction_date", "<=", summary.period_end),
            ]
            grouped = transaction_model.read_group(
                domain,
                ["emissions_kgco2e:sum"],
                ["scope"],
            )
            totals = {row["scope"]: row["emissions_kgco2e"] for row in grouped}
            count = transaction_model.search_count(domain)
            summary.write(
                {
                    "scope_1_kgco2e": round(totals.get("scope_1", 0.0), 6),
                    "scope_2_kgco2e": round(totals.get("scope_2", 0.0), 6),
                    "scope_3_kgco2e": round(totals.get("scope_3", 0.0), 6),
                    "total_kgco2e": round(sum(totals.values()), 6),
                    "transaction_count": count,
                    "last_computed_at": fields.Datetime.now(),
                }
            )
        return True


class EsgDepartmentProfile(models.Model):
    """Environmental rollup helpers on department profiles."""

    _inherit = "esg.department.profile"

    carbon_transaction_ids = fields.One2many(
        "esg.carbon.transaction",
        "department_profile_id",
        string="Carbon Transactions",
    )
    environmental_goal_ids = fields.One2many(
        "esg.environment.goal",
        "department_profile_id",
        string="Environmental Goals",
    )
    carbon_summary_ids = fields.One2many(
        "esg.department.carbon.summary",
        "department_profile_id",
        string="Carbon Summaries",
    )

    def _refresh_environmental_rollups(self) -> None:
        service = CarbonCalculationService(self.env)
        for profile in self:
            service.refresh_department_environmental_rollups(profile)

    def action_refresh_rollups(self) -> bool:
        result = super().action_refresh_rollups()
        self._refresh_environmental_rollups()
        return result
