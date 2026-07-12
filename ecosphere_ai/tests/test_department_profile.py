"""Tests for ESG department profiles."""

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestEsgDepartmentProfile(TransactionCase):
    """Verify department ESG profile constraints and computed fields."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.department = cls.env["hr.department"].create(
            {
                "name": "Sustainability",
                "company_id": cls.env.company.id,
            }
        )

    def test_profile_computes_name_and_score(self):
        profile = self.env["esg.department.profile"].create(
            {
                "department_id": self.department.id,
                "company_id": self.env.company.id,
                "environmental_score": 80,
                "social_score": 70,
                "governance_score": 90,
            }
        )

        self.assertEqual(profile.name, "Sustainability ESG Profile")
        self.assertEqual(profile.overall_score, 80.0)

    def test_profile_rejects_invalid_score(self):
        with self.assertRaises(ValidationError):
            self.env["esg.department.profile"].create(
                {
                    "department_id": self.department.id,
                    "company_id": self.env.company.id,
                    "environmental_score": -1,
                    "social_score": 70,
                    "governance_score": 90,
                }
            )
