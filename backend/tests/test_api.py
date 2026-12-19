"""API tests using a temporary SQLite database with no external services."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient
from hindsight_client.hindsight_client import RetainResponse

from app import database
from app.main import app
from app.services.hindsight_service import HindsightOperationError, hindsight_service


class BloomClockApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_path = database.DB_PATH
        database.DB_PATH = Path(self.temp_dir.name) / "test-bloomclock.db"
        self.client_context = TestClient(app)
        self.client = self.client_context.__enter__()

    def tearDown(self):
        self.client_context.__exit__(None, None, None)
        database.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_health_endpoint(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_plan_endpoint_labels_heuristic_and_its_limitations(self):
        response = self.client.post("/api/plans", json={
            "flower": "Peony", "event_date": "2026-06-08", "stem_count": 24,
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["event_date"], "2026-06-08")
        self.assertEqual(data["stem_count"], 24)
        self.assertEqual(data["confidence"], "unvalidated_heuristic")
        self.assertIn("not scientifically validated", data["rationale"])
        self.assertTrue(any("not scientific measurements" in item for item in data["limitations"]))

    def test_create_and_list_batch_using_prompt_field_names(self):
        payload = {
            "flower_name": "Peony",
            "cultivar": "Sarah Bernhardt",
            "supplier": "Local farm",
            "arrival_date": "2026-06-01",
            "initial_bloom_stage": "Tight bud",
            "quantity": 40,
            "handling_notes": "Hydrated on arrival",
            "is_synthetic": False,
        }
        created = self.client.post("/batches", json=payload)
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["flower_name"], "Peony")
        self.assertEqual(created.json()["supplier"], "Local farm")
        self.assertFalse(created.json()["is_synthetic"])

        listed = self.client.get("/batches")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()), 1)
        self.assertEqual(listed.json()[0]["initial_bloom_stage"], "Tight bud")

    def test_batch_validation_rejects_nonpositive_quantity(self):
        response = self.client.post("/batches", json={
            "flower_name": "Peony", "arrival_date": "2026-06-01",
            "initial_bloom_stage": "Bud", "quantity": 0,
        })
        self.assertEqual(response.status_code, 422)

    def test_batch_update_preserves_id_observations_outcomes_and_current_stage(self):
        batch = self.client.post("/batches", json={
            "flower": "Peony", "cultivar": "Old cultivar", "supplier": "Old farm",
            "received_date": "2026-06-01", "current_stage": "Tight bud", "quantity": 40,
            "notes": "Original handling",
        }).json()
        with patch.object(hindsight_service, "retain", return_value=None):
            observation = self.client.post(f"/batches/{batch['id']}/observations", json={
                "observed_on": "2026-06-02", "bloom_stage": "Showing colour", "notes": "Opened evenly",
            }).json()
            event = self.client.post("/events", json={
                "name": "June event", "event_date": "2026-06-08", "flower_name": "Peony",
                "desired_stage": "Event-ready", "stem_count": 8,
            }).json()
            outcome = self.client.post(f"/events/{event['id']}/outcomes", json={
                "batch_id": batch["id"], "recorded_on": "2026-06-08",
                "actual_stage": "Event-ready", "stems_used": 3, "notes": "Recorded outcome",
            })
        self.assertEqual(outcome.status_code, 201)
        observations_before = self.client.get(f"/batches/{batch['id']}/observations").json()
        outcomes_before = self.client.get(f"/batches/{batch['id']}/outcomes").json()

        updated = self.client.put(f"/batches/{batch['id']}", json={
            "flower_name": "Ranunculus", "cultivar": "New cultivar", "supplier": "New farm",
            "arrival_date": "2026-06-03", "initial_bloom_stage": "Bud", "quantity": 12,
            "handling_notes": "Updated handling",
        })

        self.assertEqual(updated.status_code, 200)
        data = updated.json()
        self.assertEqual(data["id"], batch["id"])
        self.assertEqual(data["flower"], "Ranunculus")
        self.assertEqual(data["cultivar"], "New cultivar")
        self.assertEqual(data["supplier"], "New farm")
        self.assertEqual(data["received_date"], "2026-06-03")
        self.assertEqual(data["quantity"], 12)
        self.assertEqual(data["initial_bloom_stage"], "Bud")
        self.assertEqual(data["current_stage"], "Showing colour")
        self.assertEqual(data["notes"], "Updated handling")
        self.assertEqual(self.client.get(f"/batches/{batch['id']}/observations").json(), observations_before)
        self.assertEqual(self.client.get(f"/batches/{batch['id']}/outcomes").json(), outcomes_before)
        self.assertEqual(observations_before[0]["id"], observation["id"])

    def test_batch_update_rejects_invalid_data(self):
        batch = self.client.post("/batches", json={
            "flower": "Peony", "received_date": "2026-06-01",
            "current_stage": "Tight bud", "quantity": 40,
        }).json()
        response = self.client.put(f"/batches/{batch['id']}", json={
            "flower": "Peony", "received_date": "2026-06-01",
            "initial_bloom_stage": "Tight bud", "quantity": 0,
        })
        self.assertEqual(response.status_code, 422)

    def test_batch_update_returns_not_found_for_missing_batch(self):
        response = self.client.put("/batches/999", json={
            "flower": "Peony", "received_date": "2026-06-01",
            "initial_bloom_stage": "Tight bud", "quantity": 10,
        })
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Batch not found")

    def test_observation_requires_existing_batch_and_updates_current_stage(self):
        missing = self.client.post("/batches/999/observations", json={
            "observed_on": "2026-06-02", "bloom_stage": "Showing colour",
        })
        self.assertEqual(missing.status_code, 404)

        batch = self.client.post("/batches", json={
            "flower": "Peony", "received_date": "2026-06-01",
            "current_stage": "Tight bud", "quantity": 40,
        }).json()
        observed = self.client.post(f"/batches/{batch['id']}/observations", json={
            "observed_on": "2026-06-02", "bloom_stage": "Showing colour",
        })
        self.assertEqual(observed.status_code, 201)
        listed = self.client.get("/batches").json()[0]
        self.assertEqual(listed["latest_observed_stage"], "Showing colour")
        self.assertEqual(listed["initial_bloom_stage"], "Tight bud")

    def test_backdated_observation_does_not_replace_latest_stage(self):
        batch = self.client.post("/batches", json={
            "flower": "Peony", "received_date": "2026-06-01",
            "current_stage": "Tight bud", "quantity": 40,
        }).json()
        with patch.object(hindsight_service, "retain", return_value=None):
            self.client.post(f"/batches/{batch['id']}/observations", json={
                "observed_on": "2026-06-05", "bloom_stage": "Event-ready", "notes": "latest",
            })
            self.client.post(f"/batches/{batch['id']}/observations", json={
                "observed_on": "2026-06-03", "bloom_stage": "Showing colour", "notes": "backdated",
            })
        row = self.client.get("/batches").json()[0]
        self.assertEqual(row["latest_observed_stage"], "Event-ready")
        self.assertEqual(row["current_stage"], "Event-ready")

    def test_memory_endpoints_return_sdk_content_and_mark_synthetic_records(self):
        batch = self.client.post("/batches", json={
            "flower": "Peony", "received_date": "2026-06-01", "current_stage": "Tight bud",
            "quantity": 40, "is_synthetic": True,
        }).json()
        memory_text = f"ILLUSTRATIVE SYNTHETIC EXPERIENCE. Batch ID: {batch['id']}."
        with patch.object(hindsight_service, "recall", return_value=[{
            "text": memory_text, "type": "experience", "batch_ids": [str(batch["id"])],
        }]) as recall:
            response = self.client.get("/memory/recall", params={"flower_name": "Peony"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["memories"][0]["is_synthetic"])
        recall.assert_called_once()

        with patch.object(hindsight_service, "reflect", return_value={
            "text": "Observed outcome only.", "based_on": ["memory-1"], "batch_ids": [str(batch["id"])],
        }) as reflect:
            response = self.client.post("/memory/reflect", json={"query": "What happened to Peony?"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["text"], "Observed outcome only.")
        self.assertEqual(response.json()["memory_status"], "connected")
        self.assertIn("State the limits", reflect.call_args.kwargs["query"])

    def test_memory_disabled_reports_errors_without_fabricating_memories(self):
        with patch.object(hindsight_service, "status", return_value={
            "status": "missing_api_key", "configured": False, "message": "Set HINDSIGHT_API_KEY.",
        }):
            status = self.client.get("/memory/status")
        self.assertEqual(status.json()["status"], "missing_api_key")

        with patch.object(hindsight_service, "recall", side_effect=HindsightOperationError("missing_api_key")):
            response = self.client.get("/memory/recall", params={"flower_name": "Peony"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["memory_status"], "missing_api_key")

        with patch.object(hindsight_service, "reflect", side_effect=HindsightOperationError("missing_api_key")):
            response = self.client.post("/memory/reflect", json={"query": "Summarize Peony history"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["memory_status"], "missing_api_key")

    def test_recommendation_evidence_marks_synthetic_sources(self):
        batch = self.client.post("/batches", json={
            "flower": "Peony", "cultivar": "Fictional", "received_date": "2026-06-01",
            "current_stage": "Event-ready", "quantity": 40, "is_synthetic": True,
        }).json()
        with patch.object(hindsight_service, "recall", return_value=[]), \
             patch.object(hindsight_service, "retain", return_value=None):
            event = self.client.post("/events", json={
                "name": "Synthetic example event", "event_date": "2026-06-08", "flower_name": "Peony",
                "desired_stage": "Event-ready", "stem_count": 20,
            }).json()
            outcome = self.client.post(f"/events/{event['id']}/outcomes", json={
                "batch_id": batch["id"], "recorded_on": "2026-06-08", "actual_stage": "Event-ready",
                "stems_used": 20, "notes": "Synthetic example only.",
            })
        self.assertTrue(outcome.json()["stored_in_hindsight"])
        memory = {
            "text": f"ILLUSTRATIVE SYNTHETIC EXPERIENCE. Batch ID: {batch['id']}.",
            "type": "experience", "batch_ids": [str(batch["id"])],
        }
        with patch.object(hindsight_service, "recall", return_value=[memory]):
            response = self.client.get(f"/events/{event['id']}/recommendations")
        self.assertEqual(response.status_code, 200)
        evidence = response.json()["historical_evidence"]
        self.assertTrue(next(item for item in evidence if item["source"] == "Hindsight")["is_synthetic"])
        sqlite_evidence = next(item for item in evidence if item["source"].startswith("SQLite"))
        self.assertTrue(sqlite_evidence["is_synthetic"])

    def test_create_and_list_event(self):
        response = self.client.post("/events", json={
            "event_name": "Saturday readiness target", "event_date": "2026-06-06",
            "flower_name": "Peony", "desired_bloom_stage": "Event-ready",
            "required_quantity": 40,
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["event_name"], "Saturday readiness target")
        self.assertEqual(response.json()["flower_name"], "Peony")
        self.assertEqual(len(self.client.get("/events").json()), 1)
        self.assertEqual(len(self.client.get("/api/events").json()), 1)

    def test_outcome_quantity_is_validated_and_applied_atomically(self):
        batch = self.client.post("/batches", json={
            "flower": "Peony", "received_date": "2026-06-01", "current_stage": "Tight bud", "quantity": 10,
        }).json()
        with patch.object(hindsight_service, "recall", return_value=[]), \
             patch.object(hindsight_service, "retain", return_value=None):
            event = self.client.post("/events", json={
                "name": "Quantity check", "event_date": "2026-06-08", "flower_name": "Peony",
                "desired_stage": "Event-ready", "stem_count": 5,
            }).json()
            invalid = self.client.post(f"/events/{event['id']}/outcomes", json={
                "batch_id": batch["id"], "recorded_on": "2026-06-08", "actual_stage": "Event-ready",
                "stems_used": 11,
            })
            self.assertEqual(invalid.status_code, 400)
            self.assertEqual(self.client.get("/batches").json()[0]["quantity"], 10)

            saved = self.client.post(f"/events/{event['id']}/outcomes", json={
                "batch_id": batch["id"], "recorded_on": "2026-06-08", "actual_stage": "Event-ready",
                "stems_used": 3,
            })
        self.assertEqual(saved.status_code, 201)
        self.assertEqual(self.client.get("/batches").json()[0]["quantity"], 7)
        outcomes = self.client.get(f"/batches/{batch['id']}/outcomes").json()
        self.assertEqual(len(outcomes), 1)
        self.assertEqual(outcomes[0]["stems_used"], 3)

    def test_batch_to_retained_outcome_to_later_recommendation_flow(self):
        class MemoryClient:
            def __init__(self):
                self.retained = []

            async def aretain(self, **payload):
                self.retained.append(payload["content"])
                return RetainResponse(
                    success=True,
                    bank_id=payload["bank_id"],
                    items_count=1,
                    var_async=False,
                )

            async def arecall(self, **payload):
                return SimpleNamespace(results=[SimpleNamespace(text=text, type="experience") for text in self.retained])

        memory_client = MemoryClient()
        with patch.object(hindsight_service, "_get_client", return_value=memory_client):
            first = self.client.post("/batches", json={
                "flower_name": "Peony", "cultivar": "Sarah Bernhardt", "supplier": "Local farm",
                "arrival_date": "2026-06-01", "initial_bloom_stage": "Tight bud", "quantity": 40,
                "handling_notes": "Hydrated on arrival",
            })
            self.assertEqual(first.status_code, 201)
            batch_id = first.json()["id"]

            observation = self.client.post(f"/batches/{batch_id}/observations", json={
                "observed_on": "2026-06-02", "bloom_stage": "Showing colour", "notes": "Opening evenly",
            })
            self.assertEqual(observation.status_code, 201)
            self.assertTrue(observation.json()["memory_saved"])

            event = self.client.post("/events", json={
                "event_name": "June bloom-stage scenario", "event_date": "2026-06-08", "flower_name": "Peony",
                "desired_bloom_stage": "Event-ready", "required_quantity": 24,
            })
            self.assertEqual(event.status_code, 201)
            event_id = event.json()["id"]
            initial_matches = self.client.get(f"/events/{event_id}/recommendations")
            self.assertEqual(initial_matches.status_code, 200)
            self.assertTrue(initial_matches.json()["recommendations"])

            outcome = self.client.post(f"/events/{event_id}/outcomes", json={
                "batch_id": batch_id, "recorded_on": "2026-06-08", "actual_stage": "Event-ready",
                "stems_used": 24, "notes": "Opened as requested for the event.",
            })
            self.assertEqual(outcome.status_code, 201)
            self.assertTrue(outcome.json()["stored_in_sqlite"])
            self.assertTrue(outcome.json()["stored_in_hindsight"])

            second = self.client.post("/batches", json={
                "flower_name": "Peony", "cultivar": "Sarah Bernhardt", "arrival_date": "2026-06-07",
                "initial_bloom_stage": "Showing colour", "quantity": 32,
            })
            self.assertEqual(second.status_code, 201)
            later_matches = self.client.get(f"/events/{event_id}/recommendations")
            self.assertEqual(later_matches.status_code, 200)
            payload = later_matches.json()
            self.assertEqual(payload["memory_status"], "connected")
            next_batch = next(row for row in payload["recommendations"] if row["batch_id"] == second.json()["id"])
            self.assertIn(batch_id, next_batch["historical_supporting_batch_ids"])

            activity = self.client.get("/api/memory/activity")
            self.assertEqual(activity.status_code, 200)
            self.assertTrue(any(row["kind"] == "outcome" for row in activity.json()))

    def test_development_cors_allows_vite_localhost_origins(self):
        response = self.client.options("/api/batches", headers={
            "Origin": "http://127.0.0.1:5173", "Access-Control-Request-Method": "GET",
        })
        self.assertEqual(response.headers.get("access-control-allow-origin"), "http://127.0.0.1:5173")


if __name__ == "__main__":
    unittest.main()
