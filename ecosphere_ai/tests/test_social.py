"""Tests for EcoSphere AI social management."""

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestSocialModule(TransactionCase):
    """Verify CSR, participation, and training rollups."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.department = cls.env["hr.department"].create(
            {
                "name": "People",
                "company_id": cls.env.company.id,
            }
        )
        cls.profile = cls.env["esg.department.profile"].create(
            {
                "department_id": cls.department.id,
                "company_id": cls.env.company.id,
            }
        )
        cls.employee = cls.env["hr.employee"].create(
            {
                "name": "CSR Employee",
                "department_id": cls.department.id,
                "company_id": cls.env.company.id,
            }
        )

    def test_csr_activity_workflow_and_rollup(self):
        activity = self.env["esg.csr.activity"].create(
            {
                "name": "Community Cleanup",
                "department_profile_id": self.profile.id,
                "company_id": self.env.company.id,
                "target_participant_count": 5,
            }
        )
        activity.action_approve()

        self.assertEqual(activity.state, "approved")
        self.assertEqual(self.profile.csr_activity_count, 1)

    def test_csr_participation_approval_updates_metrics(self):
        activity = self.env["esg.csr.activity"].create(
            {
                "name": "Volunteer Day",
                "department_profile_id": self.profile.id,
                "company_id": self.env.company.id,
            }
        )
        participation = self.env["esg.csr.participation"].create(
            {
                "activity_id": activity.id,
                "employee_id": self.employee.id,
                "hours": 3,
            }
        )

        participation.action_submit()
        participation.action_approve()

        self.assertEqual(participation.state, "approved")
        self.assertEqual(activity.approved_participation_count, 1)
        self.assertEqual(activity.total_hours, 3.0)

    def test_training_completion_updates_department_rate_and_score(self):
        program = self.env["esg.training.program"].create(
            {
                "name": "ESG Awareness",
                "company_id": self.env.company.id,
                "duration_hours": 2,
            }
        )
        completion = self.env["esg.training.completion"].create(
            {
                "department_profile_id": self.profile.id,
                "company_id": self.env.company.id,
                "program_id": program.id,
                "employee_id": self.employee.id,
                "completion_percent": 25,
            }
        )

        completion.action_mark_completed()

        self.assertEqual(completion.completion_percent, 100.0)
        self.assertEqual(self.profile.training_completion_rate, 100.0)
        self.assertGreaterEqual(self.profile.social_score, 60.0)

    def test_csr_activity_rejects_invalid_date_range(self):
        with self.assertRaises(ValidationError):
            self.env["esg.csr.activity"].create(
                {
                    "name": "Invalid CSR",
                    "department_profile_id": self.profile.id,
                    "company_id": self.env.company.id,
                    "date_start": "2026-08-01",
                    "date_end": "2026-07-01",
                }
            )

    def test_training_completion_rejects_invalid_percent(self):
        program = self.env["esg.training.program"].create(
            {
                "name": "Safety Training",
                "company_id": self.env.company.id,
            }
        )

        with self.assertRaises(ValidationError):
            self.env["esg.training.completion"].create(
                {
                    "department_profile_id": self.profile.id,
                    "company_id": self.env.company.id,
                    "program_id": program.id,
                    "employee_id": self.employee.id,
                    "completion_percent": 150,
                }
            )
