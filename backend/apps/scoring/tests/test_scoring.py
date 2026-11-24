"""
Pure unit tests for scoring engine (weights, gaps, readiness).
NO ORM imports. Runs with zero database dependency.
"""

import unittest
from apps.scoring.gaps import SkillRequirement, StudentSkillInput, analyze_gaps
from apps.scoring.readiness import ComponentInput, compute_readiness
from apps.scoring.weights import (
    COMPONENT_WEIGHTS,
    INSUFFICIENT_DATA_PRIOR,
    PROVENANCE_CONFIDENCE,
    WEIGHTS_VERSION,
)


class PureScoringEngineTests(unittest.TestCase):
    def test_weights_sum_to_100(self):
        """Weights version must sum to exactly 100."""
        self.assertEqual(sum(COMPONENT_WEIGHTS.values()), 100)
        self.assertEqual(len(COMPONENT_WEIGHTS), 8)

    def test_unmeasured_components_score_50_with_insufficient_data_prior(self):
        """Honesty rule: unmeasured components score 50 (neutral prior) with status insufficient_data, never 0."""
        self.assertEqual(INSUFFICIENT_DATA_PRIOR, 50.0)
        res = compute_readiness([])  # zero inputs provided
        self.assertEqual(res["overall_score"], 50)
        self.assertEqual(res["confidence"], "none")
        self.assertEqual(len(res["insufficient_components"]), 8)
        for comp in res["components"].values():
            self.assertEqual(comp["score"], 50)
            self.assertEqual(comp["status"], "insufficient_data")
            self.assertFalse(comp["is_measured"])

    def test_self_reported_discounted_to_85_percent(self):
        """Self-reported skills must be multiplied by 0.85; verified is 1.0."""
        self.assertEqual(PROVENANCE_CONFIDENCE["self"], 0.85)
        self.assertEqual(PROVENANCE_CONFIDENCE["quiz"], 1.0)
        self.assertEqual(PROVENANCE_CONFIDENCE["certificate"], 0.95)

        reqs = [
            SkillRequirement(slug="python", name="Python", required_level=100, weight=1.0)
        ]
        self_reported = [StudentSkillInput(slug="python", name="Python", level=100, provenance="self")]
        res_self = analyze_gaps(reqs, self_reported)
        self.assertEqual(res_self["gaps"][0]["effective_level"], 85.0)

        verified = [StudentSkillInput(slug="python", name="Python", level=100, provenance="quiz")]
        res_verified = analyze_gaps(reqs, verified)
        self.assertEqual(res_verified["gaps"][0]["effective_level"], 100.0)

    def test_improving_skill_never_lowers_score(self):
        """Improving a skill must strictly increase or maintain match score."""
        reqs = [
            SkillRequirement(slug="python", name="Python", required_level=80, weight=2.0),
            SkillRequirement(slug="sql", name="SQL", required_level=70, weight=1.5),
        ]
        skill_v1 = [StudentSkillInput(slug="python", name="Python", level=30, provenance="self")]
        res_v1 = analyze_gaps(reqs, skill_v1)

        skill_v2 = [StudentSkillInput(slug="python", name="Python", level=60, provenance="self")]
        res_v2 = analyze_gaps(reqs, skill_v2)

        self.assertGreaterEqual(res_v2["match_score"], res_v1["match_score"])

    def test_strongest_weakest_rank_by_own_score_not_weighted(self):
        """Section E Bug 11: Rank strongest/weakest by component's OWN score (0-100), not weighted contribution."""
        # technical_skills weight=25, score=60 -> contribution = 15.0
        # resume weight=10, score=90 -> contribution = 9.0
        # If ranked by weighted contribution, technical_skills (15.0) would falsely be 'strongest' over resume (9.0).
        # But by own score: resume (90) is strongest, technical_skills (60) is weakest!
        inputs = [
            ComponentInput(key="technical_skills", has_data=True, score=60.0),
            ComponentInput(key="resume", has_data=True, score=90.0),
        ]
        res = compute_readiness(inputs)
        self.assertEqual(res["strongest"]["key"], "resume")
        self.assertEqual(res["strongest"]["score"], 90.0)
        self.assertEqual(res["weakest"]["key"], "technical_skills")
        self.assertEqual(res["weakest"]["score"], 60.0)

    def test_gap_analysis_priority_bands_and_top_actions(self):
        """Gap analysis correctly categorizes critical/high/medium/low and produces at most 3 prioritized actions."""
        reqs = [
            SkillRequirement(slug="python", name="Python", required_level=100, weight=2.0),
            SkillRequirement(slug="django", name="Django", required_level=80, weight=2.0),
            SkillRequirement(slug="sql", name="SQL", required_level=60, weight=1.0),
            SkillRequirement(slug="docker", name="Docker", required_level=50, weight=1.0),
        ]
        # python: level 10 -> effective 8.5 -> gap_ratio (100 - 8.5)/100 = 0.915 >= 0.60 -> critical
        # django: level 0 -> gap_ratio 1.0 >= 0.60 -> critical
        # sql: level 50 -> effective 42.5 -> gap (60 - 42.5)/60 = 0.291 >= 0.15 -> medium
        # docker: level 50 verified -> effective 50 -> gap 0.0 -> priority none
        student_skills = [
            StudentSkillInput(slug="python", name="Python", level=10, provenance="self"),
            StudentSkillInput(slug="sql", name="SQL", level=50, provenance="self"),
            StudentSkillInput(slug="docker", name="Docker", level=50, provenance="quiz"),
        ]
        analysis = analyze_gaps(reqs, student_skills)
        self.assertEqual(analysis["summary"]["critical"], 2)
        self.assertEqual(analysis["summary"]["met"], 1)
        self.assertLessEqual(len(analysis["top_actions"]), 3)
        # Verify action reason format cites numbers
        top_action = analysis["top_actions"][0]
        self.assertIn("required at", top_action["reason"])
        self.assertIn("verified level", top_action["reason"])
