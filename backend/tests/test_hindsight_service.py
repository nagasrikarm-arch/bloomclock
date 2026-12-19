"""Hindsight service tests; live cloud coverage uses the real configured SDK."""
import asyncio
import os
import unittest
import uuid
from unittest.mock import patch

from dotenv import load_dotenv
from hindsight_client.hindsight_client import RecallResponse, ReflectResponse, RetainResponse
from hindsight_client_api.models.reflect_based_on import ReflectBasedOn
from hindsight_client_api.models.reflect_directive import ReflectDirective
from hindsight_client_api.models.reflect_fact import ReflectFact
from hindsight_client_api.models.reflect_mental_model import ReflectMentalModel
from hindsight_client_api.models.recall_result import RecallResult

from app.services.hindsight_service import HindsightOperationError, HindsightService

load_dotenv()


class HindsightServiceUnitTests(unittest.TestCase):
    def test_missing_api_key_is_reported_without_a_sdk_call(self):
        with patch.dict(os.environ, {"HINDSIGHT_API_KEY": ""}, clear=False):
            service = HindsightService()
        status = asyncio.run(service.status())
        self.assertEqual(status["status"], "missing_api_key")
        self.assertFalse(status["configured"])
        with self.assertRaises(HindsightOperationError) as error:
            asyncio.run(service.recall("peony batch history"))
        self.assertEqual(error.exception.code, "missing_api_key")

    def test_batch_ids_are_extracted_from_natural_language_evidence(self):
        text = "Batch ID: 42 opened evenly. Batch ID: PEO-7 needed another day. Batch ID: 42 was inspected."
        self.assertEqual(HindsightService.extract_batch_ids(text), ["42", "PEO-7"])

    def test_successful_retain_recall_and_nested_reflect_evidence(self):
        class SDKClient:
            def __init__(self):
                self.retained = []
                self.recall_calls = []
                self.reflect_calls = []

            async def aretain(self, **kwargs):
                self.retained.append(kwargs)
                return RetainResponse(
                    success=True,
                    bank_id=kwargs["bank_id"],
                    items_count=1,
                    var_async=False,
                )

            async def arecall(self, **kwargs):
                self.recall_calls.append(kwargs)
                return RecallResponse(results=[RecallResult(
                    id="memory-1",
                    text=self.retained[-1]["content"],
                    type="experience",
                )])

            async def areflect(self, **kwargs):
                self.reflect_calls.append(kwargs)
                return ReflectResponse(
                    text="The test record describes the recorded experience only.",
                    based_on=ReflectBasedOn(
                        memories=[ReflectFact(id="memory-1", text="Batch ID: 42; Event-ready.")],
                        mental_models=[ReflectMentalModel(id="model-1", text="Evidence limits.")],
                        directives=[ReflectDirective(
                            id="directive-1",
                            name="BloomClock evidence",
                            content="Do not make guarantees.",
                        )],
                    ),
                )

        service = HindsightService()
        client = SDKClient()
        with patch.dict(os.environ, {"HINDSIGHT_API_KEY": "test-only"}, clear=False), \
             patch.object(service, "_get_client", return_value=client):
            service.api_key = "test-only"

            async def exercise():
                await service.retain(
                    content="Batch ID: 42; event outcome was Event-ready.",
                    context="unit test", metadata={"batch_id": "42"},
                )
                recalled = await service.recall("Batch ID 42")
                reflection = await service.reflect(query="What happened?", context="Batch ID: 42")
                return recalled, reflection

            recalled, reflection = asyncio.run(exercise())

        self.assertEqual(client.retained[0]["bank_id"], service.bank_id)
        self.assertEqual(recalled[0]["batch_ids"], ["42"])
        self.assertEqual(reflection["text"], "The test record describes the recorded experience only.")
        self.assertEqual(reflection["based_on"], [
            "Memory: Batch ID: 42; Event-ready.",
            "Mental model: Evidence limits.",
            "Directive: BloomClock evidence: Do not make guarantees.",
        ])
        self.assertEqual(len(client.recall_calls), 1)
        self.assertEqual(len(client.reflect_calls), 1)
        self.assertTrue(client.reflect_calls[0]["include_facts"])

    def test_retain_rejects_unconfirmed_responses(self):
        responses = [
            RetainResponse(success=False, bank_id="test-bank", items_count=1, var_async=False),
            RetainResponse(success=True, bank_id="test-bank", items_count=0, var_async=False),
        ]
        for response in responses:
            class SDKClient:
                async def aretain(self, **kwargs):
                    return response

            service = HindsightService()
            with self.subTest(success=response.success, items_count=response.items_count), \
                 patch.object(service, "_get_client", return_value=SDKClient()):
                with self.assertRaises(HindsightOperationError) as error:
                    asyncio.run(service.retain(
                        content="Test-only record",
                        context="Unit test",
                        metadata={"kind": "unit_test"},
                    ))
            self.assertEqual(error.exception.code, "retain_not_confirmed")

    def test_reflect_returns_empty_evidence_when_sdk_has_none(self):
        class SDKClient:
            async def areflect(self, **kwargs):
                self.request = kwargs
                return ReflectResponse(text="No source evidence was returned.", based_on=None)

        service = HindsightService()
        client = SDKClient()
        with patch.object(service, "_get_client", return_value=client):
            reflection = asyncio.run(service.reflect(query="Summarize relevant experiences"))

        self.assertEqual(reflection["text"], "No source evidence was returned.")
        self.assertEqual(reflection["based_on"], [])
        self.assertTrue(client.request["include_facts"])

    def test_failure_logs_do_not_include_request_content(self):
        class SDKClient:
            async def aretain(self, **kwargs):
                raise RuntimeError("sensitive request content must not be logged")

        service = HindsightService()
        with patch.object(service, "_get_client", return_value=SDKClient()):
            with self.assertLogs("app.services.hindsight_service", level="WARNING") as captured:
                with self.assertRaises(HindsightOperationError):
                    asyncio.run(service.retain(
                        content="private test payload",
                        context="private context",
                        metadata={"kind": "unit_test"},
                    ))

        log_output = " ".join(captured.output)
        self.assertIn("RuntimeError", log_output)
        self.assertNotIn("sensitive request content", log_output)
        self.assertNotIn("private test payload", log_output)
        self.assertNotIn("private context", log_output)


class HindsightCloudIntegrationTests(unittest.TestCase):
    """When credentials exist, exercise real retain and recall against the bank."""

    @unittest.skipUnless(
        os.getenv("HINDSIGHT_API_KEY") and os.getenv("HINDSIGHT_RUN_LIVE_TESTS") == "1",
        "Set HINDSIGHT_RUN_LIVE_TESTS=1 with valid Hindsight credentials for live integration",
    )
    def test_live_retain_recall_and_reflect(self):
        service = HindsightService()
        marker = f"BC-LIVE-{uuid.uuid4().hex}"
        batch_id = f"TEST-{uuid.uuid4().hex[:12]}"
        memory_text = f"BloomClock integration check {marker}. Batch ID: {batch_id}. Peony Sarah Bernhardt began at tight bud and opened evenly."
        async def exercise_live_cloud():
            try:
                status = await service.status()
                self.assertEqual(status["status"], "connected", status["message"])
                await service.retain(
                    content=memory_text,
                    context="Automated BloomClock SDK integration check",
                    metadata={"batch_id": batch_id, "kind": "integration_test"},
                )
                results = await service.recall(f"BloomClock integration check {marker} Batch ID {batch_id}")
                self.assertTrue(any(marker in item["text"] for item in results), "The retained memory was not returned by Hindsight recall")
                self.assertTrue(any(batch_id in item["batch_ids"] for item in results))
                reflection = await service.reflect(
                    query=f"Summarize this integration check {marker} and state evidence limits.",
                )
                self.assertTrue(reflection["text"].strip(), "Hindsight reflect returned no text")
                self.assertTrue(reflection["based_on"], "Hindsight reflect returned no source evidence")
                self.assertTrue(
                    any(batch_id in item or "tight bud" in item.lower() for item in reflection["based_on"]),
                    "Hindsight reflect evidence did not match the retained test experience",
                )
            finally:
                await service.close()

        asyncio.run(exercise_live_cloud())


if __name__ == "__main__":
    unittest.main()
