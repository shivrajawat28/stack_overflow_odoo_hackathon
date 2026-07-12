"""Tests for EcoSphere AI environmental management."""

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestEnvironmentalModule(TransactionCase):
    """Verify carbon calculations, goals, and summaries."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.department = cls.env["hr.department"].create(
            {
                "name": "Facilities",
                "company_id": cls.env.company.id,
            }
        )
        cls.profile = cls.env["esg.department.profile"].create(
            {
                "department_id": cls.department.id,
                "company_id": cls.env.company.id,
            }
        )
        cls.factor = cls.env["esg.emission.factor"].create(
            {
                "name": "Grid Electricity",
                "code": "GRID-ELECTRICITY",
                "category": "electricity",
                "scope": "scope_2",
                "unit": "kWh",
                "factor_value": 0.5,
                "company_id": cls.env.company.id,
            }
        )

    def test_carbon_transaction_computes_emissions(self):
        transaction = self.env["esg.carbon.transaction"].create(
            {
                "department_profile_id": self.profile.id,
                "company_id": self.env.company.id,
                "emission_factor_id": self.factor.id,
                "quantity": 200,
            }
        )

        self.assertEqual(transaction.emissions_kgco2e, 100.0)

    def test_confirmed_transaction_updates_department_rollup(self):
        transaction = self.env["esg.carbon.transaction"].create(
            {
                "department_profile_id": self.profile.id,
                "company_id": self.env.company.id,
                "emission_factor_id": self.factor.id,
                "quantity": 300,
            }
        )

        transaction.action_confirm()

        self.assertEqual(self.profile.total_carbon_emissions, 150.0)
        self.assertEqual(self.profile.carbon_emission_unit, "kgco2e")

    def test_environment_goal_progress_updates_department_score(self):
        goal = self.env["esg.environment.goal"].create(
            {
                "name": "Reduce electricity emissions",
                "department_profile_id": self.profile.id,
                "company_id": self.env.company.id,
                "baseline_value": 1000,
                "target_value": 500,
                "current_value": 750,
                "date_end": "2026-12-31",
            }
        )

        goal.action_approve()

        self.assertEqual(goal.progress_percent, 50.0)
        self.assertEqual(self.profile.active_environmental_goal_count, 1)
        self.assertEqual(self.profile.environmental_score, 50.0)

    def test_carbon_summary_recomputes_scope_totals(self):
        transaction = self.env["esg.carbon.transaction"].create(
            {
                "department_profile_id": self.profile.id,
                "company_id": self.env.company.id,
                "emission_factor_id": self.factor.id,
                "quantity": 400,
                "transaction_date": "2026-07-10",
            }
        )
        transaction.action_confirm()

        summary = self.env["esg.department.carbon.summary"].create(
            {
                "department_profile_id": self.profile.id,
                "company_id": self.env.company.id,
                "period_start": "2026-07-01",
                "period_end": "2026-07-31",
            }
        )
        summary.action_recompute()

        self.assertEqual(summary.scope_2_kgco2e, 200.0)
        self.assertEqual(summary.total_kgco2e, 200.0)
        self.assertEqual(summary.transaction_count, 1)

    def test_emission_factor_rejects_invalid_validity_range(self):
        with self.assertRaises(ValidationError):
            self.env["esg.emission.factor"].create(
                {
                    "name": "Invalid Factor",
                    "code": "INVALID-FACTOR",
                    "category": "fuel",
                    "scope": "scope_1",
                    "unit": "liter",
                    "factor_value": 2.0,
                    "valid_from": "2026-08-01",
                    "valid_to": "2026-07-01",
                    "company_id": self.env.company.id,
                }
            )
