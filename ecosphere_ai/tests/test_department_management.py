"""Tests for ESG department management behavior."""

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestEsgDepartmentManagement(TransactionCase):
    """Verify department profile management features."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.manager = cls.env["res.users"].with_context(no_reset_password=True).create(
            {
                "name": "Product ESG Manager",
                "login": "product.esg.manager@example.com",
                "email": "product.esg.manager@example.com",
                "groups_id": [(6, 0, [cls.env.ref("ecosphere_ai.group_esg_manager").id])],
            }
        )

    def _create_department(self, name):
        return self.env["hr.department"].create(
            {
                "name": name,
                "company_id": self.env.company.id,
            }
        )

    def test_profile_tracks_target_gap_and_band(self):
        department = self._create_department("Product Score")
        profile = self.env["esg.department.profile"].create(
            {
                "department_id": department.id,
                "company_id": self.env.company.id,
                "target_score": 90,
                "environmental_score": 80,
                "social_score": 70,
                "governance_score": 90,
            }
        )

        self.assertEqual(profile.overall_score, 80.0)
        self.assertEqual(profile.score_gap, 10.0)
        self.assertEqual(profile.performance_band, "good")

    def test_profile_rejects_negative_rollups(self):
        department = self._create_department("Product Rollups")
        with self.assertRaises(ValidationError):
            self.env["esg.department.profile"].create(
                {
                    "department_id": department.id,
                    "company_id": self.env.company.id,
                    "total_carbon_emissions": -1,
                }
            )

    def test_profile_syncs_department_scope_to_manager(self):
        department = self._create_department("Product Scope")
        profile = self.env["esg.department.profile"].create(
            {
                "department_id": department.id,
                "company_id": self.env.company.id,
                "manager_user_id": self.manager.id,
            }
        )

        self.assertIn(profile.department_id, self.manager.ecosphere_department_ids)

    def test_department_action_creates_single_profile(self):
        department = self._create_department("Product Action")
        action = department.action_create_ecosphere_profile()
        profile = self.env["esg.department.profile"].browse(action["res_id"])
        second_action = department.action_create_ecosphere_profile()

        self.assertEqual(profile.department_id, department)
        self.assertEqual(action["res_id"], second_action["res_id"])

    def test_profile_dashboard_summary_is_serializable(self):
        department = self._create_department("Product Summary")
        profile = self.env["esg.department.profile"].create(
            {
                "department_id": department.id,
                "company_id": self.env.company.id,
                "environmental_score": 85,
                "social_score": 85,
                "governance_score": 85,
            }
        )

        summary = profile.get_department_dashboard_summary()

        self.assertEqual(summary["department_id"], department.id)
        self.assertEqual(summary["scores"]["overall"], 85.0)
        self.assertEqual(summary["scores"]["band"], "excellent")
