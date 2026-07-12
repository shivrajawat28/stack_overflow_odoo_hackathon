"""Tests for the ESG scoring foundation."""

from odoo.tests.common import TransactionCase

from odoo.addons.ecosphere_ai.services.scoring_service import EsgScoringService


class TestEsgScoringService(TransactionCase):
    """Verify weighted ESG score calculations."""

    def test_compute_overall_score_uses_default_weights(self):
        service = EsgScoringService(self.env)

        score = service.compute_overall_score(
            environmental_score=80,
            social_score=70,
            governance_score=90,
        )

        self.assertEqual(score, 80.0)

    def test_compute_overall_score_clamps_value(self):
        service = EsgScoringService(self.env)

        score = service.compute_overall_score(
            environmental_score=150,
            social_score=150,
            governance_score=150,
        )

        self.assertEqual(score, 100.0)
