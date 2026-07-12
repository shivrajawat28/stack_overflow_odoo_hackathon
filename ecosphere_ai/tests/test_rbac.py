"""Tests for EcoSphere AI role-based access control."""

from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase


class TestEcoSphereRbac(TransactionCase):
    """Validate department-scoped access for ESG roles."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.department_a = cls.env["hr.department"].create(
            {"name": "Operations", "company_id": cls.env.company.id}
        )
        cls.department_b = cls.env["hr.department"].create(
            {"name": "Finance", "company_id": cls.env.company.id}
        )
        cls.profile_a = cls.env["esg.department.profile"].create(
            {"department_id": cls.department_a.id, "company_id": cls.env.company.id}
        )
        cls.profile_b = cls.env["esg.department.profile"].create(
            {"department_id": cls.department_b.id, "company_id": cls.env.company.id}
        )

        cls.employee_user = cls._create_user(
            "esg.employee@example.com",
            "ecosphere_ai.group_esg_employee",
            cls.department_a,
        )
        cls.manager_user = cls._create_user(
            "esg.manager@example.com",
            "ecosphere_ai.group_esg_manager",
            cls.department_a,
        )
        cls.auditor_user = cls._create_user(
            "esg.auditor@example.com",
            "ecosphere_ai.group_esg_auditor",
            cls.department_a,
        )

    @classmethod
    def _create_user(cls, login, group_xmlid, department):
        group = cls.env.ref(group_xmlid)
        return cls.env["res.users"].with_context(no_reset_password=True).create(
            {
                "name": login,
                "login": login,
                "email": login,
                "groups_id": [(6, 0, [group.id])],
                "ecosphere_department_ids": [(6, 0, [department.id])],
            }
        )

    def test_employee_reads_only_assigned_department_profiles(self):
        visible_profiles = self.env["esg.department.profile"].with_user(
            self.employee_user
        ).search([])

        self.assertIn(self.profile_a, visible_profiles)
        self.assertNotIn(self.profile_b, visible_profiles)

    def test_employee_cannot_write_department_profile(self):
        with self.assertRaises(AccessError):
            self.profile_a.with_user(self.employee_user).write({"social_score": 30})

    def test_manager_can_write_assigned_department_profile(self):
        self.profile_a.with_user(self.manager_user).write({"social_score": 30})

        self.assertEqual(self.profile_a.social_score, 30)

    def test_auditor_can_read_all_company_profiles_but_not_write(self):
        visible_profiles = self.env["esg.department.profile"].with_user(
            self.auditor_user
        ).search([])

        self.assertIn(self.profile_a, visible_profiles)
        self.assertIn(self.profile_b, visible_profiles)
        with self.assertRaises(AccessError):
            self.profile_a.with_user(self.auditor_user).write({"social_score": 20})
