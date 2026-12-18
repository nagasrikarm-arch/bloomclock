"""Hindsight service tests; live cloud coverage uses the real configured SDK."""
import asyncio
import os
import unittest
import uuid
from unittest.mock import patch

from dotenv import load_dotenv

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

    def test_retain_recall_and_reflect_use_the_real_sdk_interface(self):
        class SDKClient:
            def __init__(self):
                self.retained = []
                self.recall_calls = []
                self.reflect_calls = []

            async def aretain(self, **kwargs):
                self.retained.append(kwargs)

            async def arecall(self, **kwargs):
                self.recall_calls.append(kwargs)
                return type("Response", (), {"results": [type("Memory", (), {
                    "text": self.retained[-1]["content"], "type": "experience"
                })()]})()

            async def areflect(self, **kwargs):
                self.reflect_calls.append(kwargs)
                return type("Reflection", (), {"text": "Recorded outcome only; no guarantee.", "based_on": ["memory-1"]})()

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
        self.assertEqual(reflection["text"], "Recorded outcome only; no guarantee.")
        self.assertEqual(reflection["based_on"], ["memory-1"])
        self.assertEqual(len(client.recall_calls), 1)
        self.assertEqual(len(client.reflect_calls), 1)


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
                    context=memory_text,
                )
                self.assertTrue(reflection["text"].strip(), "Hindsight reflect returned no text")
            finally:
                await service.close()

        asyncio.run(exercise_live_cloud())


if __name__ == "__main__":
    unittest.main()
