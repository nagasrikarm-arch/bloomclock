"""API tests using a temporary SQLite database with no external services."""
import tempfile
import unittest
import hashlib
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
        self.cookie_patch = patch.dict("os.environ", {"COOKIE_SECURE": "false", "FRONTEND_ORIGINS": "http://127.0.0.1:5173"})
        self.cookie_patch.start()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_path = database.DB_PATH
        database.DB_PATH = Path(self.temp_dir.name) / "test-bloomclock.db"
        self.client_context = TestClient(app)
        self.client = self.client_context.__enter__()
        auth = self.client.post("/api/auth/register", json={"email": "owner@example.test", "password": "correct horse battery staple"})
        self.assertEqual(auth.status_code, 201, auth.text)
        check = self.client.get("/api/auth/session")
        self.assertEqual(check.status_code, 200, f"session failed; cookie_present={bool(self.client.cookies)}")
        self.client.headers.update({"X-CSRF-Token": auth.json()["csrf_token"], "Origin": "http://127.0.0.1:5173"})

    def tearDown(self):
        self.client_context.__exit__(None, None, None)
        database.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()
        self.cookie_patch.stop()

    def test_health_endpoint(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_auth_and_tenant_isolation(self):
        self.assertEqual(self.client.get("/batches").status_code, 200)
        second = TestClient(app)
        auth = second.post("/api/auth/register", json={"email": "second@example.test", "password": "correct horse battery staple"})
        second.headers.update({"X-CSRF-Token": auth.json()["csrf_token"], "Origin": "http://127.0.0.1:5173"})
        first_batch = self.client.post("/batches", json={"flower": "Peony", "received_date": "2026-06-01", "current_stage": "Bud", "quantity": 5}).json()
        self.assertEqual(second.get("/batches").json(), [])
        self.assertEqual(second.put(f"/batches/{first_batch['id']}", json={"flower": "Rose", "received_date": "2026-06-01", "initial_bloom_stage": "Bud", "quantity": 5}).status_code, 404)
        self.assertEqual(second.get(f"/batches/{first_batch['id']}/observations").status_code, 404)
        self.assertEqual(second.post(f"/batches/{first_batch['id']}/observations", json={"observed_on": "2026-06-02", "bloom_stage": "Open"}).status_code, 404)
        self.assertEqual(second.post("/events", json={"name": "Other event", "event_date": "2026-06-08", "desired_stage": "Open", "stem_count": 1}).status_code, 201)
        self.assertEqual(second.get(f"/batches/{first_batch['id']}/outcomes").status_code, 404)
        second.close()

    def test_private_endpoints_require_authentication_and_logout_revokes_session(self):
        anonymous = TestClient(app)
        self.assertEqual(anonymous.get("/batches").status_code, 401)
        session = self.client.get("/api/auth/session")
        self.assertEqual(session.status_code, 200)
        self.assertEqual(self.client.post("/api/auth/logout").status_code, 200)
        self.assertEqual(self.client.get("/batches").status_code, 401)
        anonymous.close()

    def test_invalid_login_and_session_expiry(self):
        invalid = self.client.post("/api/auth/login", json={"email": "owner@example.test", "password": "wrong password long"})
        self.assertEqual(invalid.status_code, 401)
        valid = self.client.post("/api/auth/login", json={"email": "owner@example.test", "password": "correct horse battery staple"})
        self.assertEqual(valid.status_code, 200)
        self.client.headers.update({"X-CSRF-Token": valid.json()["csrf_token"]})
        token = self.client.cookies.get("bloomclock_session")
        with database.connect() as db:
            db.execute("UPDATE sessions SET expires_at='2000-01-01T00:00:00+00:00' WHERE token_hash=?", (hashlib.sha256(token.encode()).hexdigest(),))
        self.assertEqual(self.client.get("/api/auth/session").status_code, 401)

    def test_auth_rejects_untrusted_origins(self):
        response = self.client.post("/api/auth/register", headers={"Origin": "https://attacker.invalid"}, json={
            "email": "attacker@example.test", "password": "correct horse battery staple",
        })
        self.assertEqual(response.status_code, 403)

    def test_event_and_outcome_relationships_cannot_cross_users(self):
        batch = self.client.post("/batches", json={"flower": "Peony", "received_date": "2026-06-01", "current_stage": "Bud", "quantity": 5}).json()
        event = self.client.post("/events", json={"name": "Private event", "event_date": "2026-06-08", "desired_stage": "Open", "stem_count": 1}).json()
        second = TestClient(app)
        auth = second.post("/api/auth/register", json={"email": "third@example.test", "password": "correct horse battery staple"})
        second.headers.update({"X-CSRF-Token": auth.json()["csrf_token"], "Origin": "http://127.0.0.1:5173"})
        self.assertEqual(second.get("/events").json(), [])
        self.assertEqual(second.get(f"/events/{event['id']}/recommendations").status_code, 404)
        other_event = second.post("/events", json={"name": "Other event", "event_date": "2026-06-08", "desired_stage": "Open", "stem_count": 1}).json()
        response = second.post(f"/events/{other_event['id']}/outcomes", json={"batch_id": batch["id"], "recorded_on": "2026-06-08", "actual_stage": "Open", "stems_used": 1})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(second.post(f"/events/{event['id']}/outcomes", json={"recorded_on": "2026-06-08", "actual_stage": "Open", "stems_used": 0}).status_code, 404)
        second.close()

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

    def test_shared_hindsight_memory_is_disabled_for_tenant_safety(self):
        batch = self.client.post("/batches", json={
            "flower": "Peony", "received_date": "2026-06-01", "current_stage": "Tight bud",
            "quantity": 40, "is_synthetic": True,
        }).json()
        with patch.object(hindsight_service, "recall") as recall:
            response = self.client.get("/memory/recall", params={"flower_name": "Peony"})
        self.assertEqual(response.status_code, 503)
        recall.assert_not_called()

        with patch.object(hindsight_service, "reflect") as reflect:
            response = self.client.post("/memory/reflect", json={"query": "What happened to Peony?"})
        self.assertEqual(response.status_code, 503)
        reflect.assert_not_called()

    def test_memory_disabled_reports_errors_without_fabricating_memories(self):
        with patch.object(hindsight_service, "status", return_value={
            "status": "missing_api_key", "configured": False, "message": "Set HINDSIGHT_API_KEY.",
        }):
            status = self.client.get("/memory/status")
        self.assertEqual(status.json()["status"], "disabled_for_multi_user_isolation")

        with patch.object(hindsight_service, "recall", side_effect=HindsightOperationError("missing_api_key")):
            response = self.client.get("/memory/recall", params={"flower_name": "Peony"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("disabled", response.json()["detail"])

        with patch.object(hindsight_service, "reflect", side_effect=HindsightOperationError("missing_api_key")):
            response = self.client.post("/memory/reflect", json={"query": "Summarize Peony history"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("disabled", response.json()["detail"])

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
        self.assertFalse(outcome.json()["stored_in_hindsight"])
        memory = {
            "text": f"ILLUSTRATIVE SYNTHETIC EXPERIENCE. Batch ID: {batch['id']}.",
            "type": "experience", "batch_ids": [str(batch["id"])],
        }
        with patch.object(hindsight_service, "recall", return_value=[memory]):
            response = self.client.get(f"/events/{event['id']}/recommendations")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["historical_evidence"], [])
        self.assertEqual(response.json()["memory_status"], "disabled_for_multi_user_isolation")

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
            self.assertFalse(observation.json()["memory_saved"])

            event = self.client.post("/events", json={
                "event_name": "June bloom-stage scenario", "event_date": "2026-06-08", "flower_name": "Peony",
                "desired_bloom_stage": "Event-ready", "required_quantity": 24,
            })
            self.assertEqual(event.status_code, 201)
            self.assertEqual(event.json()["memory_status"], "disabled_for_multi_user_isolation")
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
            self.assertFalse(outcome.json()["stored_in_hindsight"])

            second = self.client.post("/batches", json={
                "flower_name": "Peony", "cultivar": "Sarah Bernhardt", "arrival_date": "2026-06-07",
                "initial_bloom_stage": "Showing colour", "quantity": 32,
            })
            self.assertEqual(second.status_code, 201)
            later_matches = self.client.get(f"/events/{event_id}/recommendations")
            self.assertEqual(later_matches.status_code, 200)
            payload = later_matches.json()
            self.assertEqual(payload["memory_status"], "disabled_for_multi_user_isolation")
            next_batch = next(row for row in payload["recommendations"] if row["batch_id"] == second.json()["id"])
            self.assertEqual(next_batch["historical_supporting_batch_ids"], [])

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
