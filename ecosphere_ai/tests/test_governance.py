"""Tests for EcoSphere AI governance management."""

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestGovernanceModule(TransactionCase):
    """Verify policies, audits, compliance issues, and rollups."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.department = cls.env["hr.department"].create(
            {
                "name": "Governance",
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
                "name": "Policy Employee",
                "department_id": cls.department.id,
                "company_id": cls.env.company.id,
            }
        )

    def test_policy_publish_and_acknowledgement_rollup(self):
        policy = self.env["esg.policy"].create(
            {
                "name": "Code of Conduct",
                "code": "COC",
                "version": "1.0",
                "company_id": self.env.company.id,
                "department_profile_id": self.profile.id,
                "content": "<p>Act ethically.</p>",
            }
        )
        policy.action_publish()
        acknowledgement = self.env["esg.policy.acknowledgement"].create(
            {
                "policy_id": policy.id,
                "department_profile_id": self.profile.id,
                "employee_id": self.employee.id,
                "due_date": "2026-12-31",
            }
        )

        acknowledgement.action_acknowledge()

        self.assertEqual(policy.state, "published")
        self.assertEqual(acknowledgement.state, "acknowledged")
        self.assertEqual(policy.acknowledgement_rate, 100.0)

    def test_audit_completion_updates_governance_score(self):
        audit = self.env["esg.audit"].create(
            {
                "name": "Internal ESG Audit",
                "company_id": self.env.company.id,
                "department_profile_id": self.profile.id,
                "score": 80,
            }
        )

        audit.action_start()
        audit.action_complete()

        self.assertEqual(audit.state, "completed")
        self.assertEqual(self.profile.governance_score, 80.0)

    def test_open_compliance_issue_penalizes_governance_score(self):
        self.env["esg.audit"].create(
            {
                "name": "Clean Audit",
                "company_id": self.env.company.id,
                "department_profile_id": self.profile.id,
                "score": 100,
                "state": "completed",
            }
        )
        issue = self.env["esg.compliance.issue"].create(
            {
                "name": "Missing Evidence",
                "company_id": self.env.company.id,
                "department_profile_id": self.profile.id,
                "severity": "high",
                "due_date": "2026-09-01",
            }
        )

        self.assertEqual(issue.state, "open")
        self.assertEqual(self.profile.open_compliance_issue_count, 1)
        self.assertLess(self.profile.governance_score, 100.0)

    def test_compliance_issue_close_updates_rollup(self):
        issue = self.env["esg.compliance.issue"].create(
            {
                "name": "Policy Gap",
                "company_id": self.env.company.id,
                "department_profile_id": self.profile.id,
                "due_date": "2026-09-01",
            }
        )

        issue.action_start()
        issue.action_resolve()
        issue.action_close()

        self.assertEqual(issue.state, "closed")
        self.assertEqual(self.profile.open_compliance_issue_count, 0)

    def test_policy_rejects_invalid_review_date(self):
        with self.assertRaises(ValidationError):
            self.env["esg.policy"].create(
                {
                    "name": "Invalid Policy",
                    "code": "INVALID",
                    "version": "1.0",
                    "company_id": self.env.company.id,
                    "department_profile_id": self.profile.id,
                    "effective_date": "2026-08-01",
                    "review_date": "2026-07-01",
                    "content": "<p>Invalid.</p>",
                }
            )
