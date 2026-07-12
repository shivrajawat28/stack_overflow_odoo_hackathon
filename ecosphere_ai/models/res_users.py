"""User-level ESG authorization metadata."""

from __future__ import annotations

from odoo import api, fields, models


class ResUsers(models.Model):
    """Extends users with explicit ESG department scope."""

    _inherit = "res.users"

    ecosphere_department_ids = fields.Many2many(
        "hr.department",
        "ecosphere_user_department_rel",
        "user_id",
        "department_id",
        string="ESG Department Scope",
        help="Departments this user may access for ESG employee or manager work.",
    )
    ecosphere_managed_profile_ids = fields.One2many(
        "esg.department.profile",
        "manager_user_id",
        string="Managed ESG Profiles",
        readonly=True,
    )
    ecosphere_role_summary = fields.Char(
        string="ESG Roles",
        compute="_compute_ecosphere_role_summary",
    )

    @api.depends("groups_id")
    def _compute_ecosphere_role_summary(self) -> None:
        group_xmlids = [
            ("ecosphere_ai.group_esg_admin", "Admin"),
            ("ecosphere_ai.group_esg_manager", "Manager"),
            ("ecosphere_ai.group_esg_auditor", "Auditor"),
            ("ecosphere_ai.group_esg_employee", "Employee"),
        ]
        for user in self:
            labels = []
            for xmlid, label in group_xmlids:
                group = self.env.ref(xmlid, raise_if_not_found=False)
                if group and group in user.groups_id:
                    labels.append(label)
            user.ecosphere_role_summary = ", ".join(labels) or "No ESG role"

    def has_ecosphere_admin_access(self) -> bool:
        """Return whether the user has unrestricted ESG administration access."""
        self.ensure_one()
        return self.has_group("ecosphere_ai.group_esg_admin")
