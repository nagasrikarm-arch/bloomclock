import unittest
from datetime import date

from app.algorithms.batch_matcher import match_and_rank_batches


class BatchMatcherTests(unittest.TestCase):
    def setUp(self):
        self.event = {
            "event_date": date(2026, 9, 12),
            "desired_flower": "Peony",
            "desired_bloom_stage": "Event-ready",
            "required_quantity": 30,
        }
        self.batch = {
            "batch_id": 101,
            "flower_name": "Peony",
            "cultivar": "Sarah Bernhardt",
            "current_bloom_stage": "Event-ready",
            "available_quantity": 40,
            "handling_conditions": "hydrated, cool storage",
        }
        self.history = [
            {"batch_id": 11, "flower_name": "Peony", "cultivar": "Sarah Bernhardt", "initial_bloom_stage": "Event-ready", "handling_conditions": "hydrated, cool storage", "actual_outcome": "Event-ready"},
            {"batch_id": 12, "flower_name": "Peony", "cultivar": "Sarah Bernhardt", "initial_bloom_stage": "Event-ready", "handling_conditions": "hydrated, cool storage", "actual_outcome": "Event-ready"},
        ]

    def run_match(self, batches=None, history=None, **event_changes):
        event = {**self.event, **event_changes}
        return match_and_rank_batches(
            event_date=event["event_date"],
            desired_flower=event["desired_flower"],
            desired_bloom_stage=event["desired_bloom_stage"],
            required_quantity=event["required_quantity"],
            available_batches=[self.batch] if batches is None else batches,
            historical_batches=self.history if history is None else history,
        )

    def test_exact_match_ranks_high_with_explainable_precedents(self):
        result = self.run_match()
        recommendation = result["recommendations"][0]
        self.assertIn("At least two distinct recalled outcomes", result["historical_evidence_status"])
        self.assertEqual(recommendation["batch_id"], 101)
        self.assertEqual(recommendation["compatibility_score"], 100.0)
        self.assertEqual(recommendation["historical_supporting_batch_ids"], [11, 12])
        self.assertTrue(recommendation["human_approval_required"])
        self.assertTrue(recommendation["matching_factors"])

    def test_partial_match_scores_below_exact_match(self):
        candidate = {**self.batch, "current_bloom_stage": "Tight bud", "handling_conditions": "room temperature water"}
        result = self.run_match(batches=[candidate], desired_bloom_stage="Fully open")
        recommendation = result["recommendations"][0]
        self.assertGreater(recommendation["compatibility_score"], 0)
        self.assertLess(recommendation["compatibility_score"], 100)
        self.assertEqual(len(recommendation["historical_supporting_batch_ids"]), 2)

    def test_no_historical_match_returns_insufficient_evidence(self):
        unrelated = [{**record, "flower_name": "Tulip"} for record in self.history]
        result = self.run_match(history=unrelated)
        self.assertEqual(result["historical_evidence_status"], "Insufficient historical evidence.")
        self.assertEqual(result["recommendations"][0]["historical_supporting_batch_ids"], [])
        self.assertIn("Insufficient historical evidence.", result["recommendations"][0]["evidence_limitations"])

    def test_one_distinct_precedent_does_not_change_stage_fit_score(self):
        one_precedent = [self.history[0]]
        result = self.run_match(history=one_precedent)
        recommendation = result["recommendations"][0]
        self.assertEqual(recommendation["compatibility_score"], 100.0)
        self.assertEqual(recommendation["historical_supporting_batch_ids"], [11])
        self.assertIn("Insufficient historical evidence.", recommendation["evidence_limitations"])
        self.assertEqual(recommendation["matching_factors"][0]["name"], "Current stage fit")

    def test_same_precedent_id_in_different_types_counts_once(self):
        mixed_ids = [self.history[0], {**self.history[1], "batch_id": "11"}]
        result = self.run_match(history=mixed_ids)
        recommendation = result["recommendations"][0]
        self.assertEqual(recommendation["compatibility_score"], 100.0)
        self.assertEqual(len(recommendation["historical_supporting_batch_ids"]), 1)
        self.assertIn("Insufficient historical evidence.", recommendation["evidence_limitations"])

    def test_insufficient_quantity_excludes_batch(self):
        candidate = {**self.batch, "available_quantity": 10}
        result = self.run_match(batches=[candidate])
        self.assertEqual(result["recommendations"], [])
        self.assertIn("Insufficient quantity", result["excluded_batches"][0]["reasons"][0])

    def test_missing_batch_data_is_excluded_with_reason(self):
        candidate = {"flower_name": "Peony", "available_quantity": 40}
        result = self.run_match(batches=[candidate])
        self.assertEqual(result["recommendations"], [])
        self.assertTrue(any("Missing batch ID" in reason for reason in result["excluded_batches"][0]["reasons"]))

    def test_missing_event_data_returns_no_recommendations(self):
        result = self.run_match(desired_flower="")
        self.assertEqual(result["status"], "Missing required event data.")
        self.assertEqual(result["recommendations"], [])

    def test_no_available_batches_returns_clear_status(self):
        result = self.run_match(batches=[])
        self.assertEqual(result["status"], "No available batches.")
        self.assertEqual(result["recommendations"], [])


if __name__ == "__main__":
    unittest.main()
