"""Real Hindsight Cloud SDK integration for BloomClock's experience memory.

The bank is created and managed in Hindsight Cloud. This service deliberately
reuses the configured bank and never creates one during application startup.
"""
from __future__ import annotations

import logging
import os
import re
from typing import Any

logger = logging.getLogger(__name__)


class HindsightOperationError(RuntimeError):
    """A safe, user-facing error code for a failed Hindsight SDK operation."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class HindsightService:
    def __init__(self):
        self.api_key = os.getenv("HINDSIGHT_API_KEY", "").strip()
        self.base_url = (os.getenv("HINDSIGHT_BASE_URL") or "https://api.hindsight.ai").strip()
        self.bank_id = os.getenv("HINDSIGHT_BANK_ID", "bloomclock").strip()
        self._client: Any | None = None
        self._last_error: str | None = None

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.base_url and self.bank_id)

    def _get_client(self):
        if not self.api_key:
            raise HindsightOperationError("missing_api_key")
        if self._client is None:
            try:
                from hindsight_client import Hindsight

                self._client = Hindsight(base_url=self.base_url, api_key=self.api_key)
            except Exception as exc:
                raise HindsightOperationError(self._error_code(exc, "client_initialization_failed")) from None
        return self._client

    @staticmethod
    def _error_code(exc: Exception, fallback: str = "connection_error") -> str:
        response = getattr(exc, "response", None)
        status_code = (
            getattr(exc, "status_code", None)
            or getattr(exc, "status", None)
            or getattr(response, "status_code", None)
        )
        return {
            400: "invalid_request",
            401: "invalid_api_key",
            403: "bank_access_denied",
            402: "credits_exhausted",
            404: "bank_not_found",
        }.get(status_code, fallback)

    @staticmethod
    def _log_failure(operation: str, code: str, exc: Exception) -> None:
        logger.warning(
            "Hindsight %s failed (code=%s, exception_type=%s)",
            operation,
            code,
            type(exc).__name__,
        )

    async def status(self) -> dict[str, Any]:
        """Probe the configured bank using documented recall and report status."""
        if not self.api_key:
            return self._status_payload("missing_api_key", "Set HINDSIGHT_API_KEY on the backend.")
        if not self.bank_id:
            return self._status_payload("missing_bank_id", "Set HINDSIGHT_BANK_ID to an existing bank.")
        try:
            await self._get_client().arecall(bank_id=self.bank_id, query="BloomClock memory connection check", budget="low")
            self._last_error = None
            return self._status_payload("connected", "Hindsight Cloud is reachable and the configured bank is available.")
        except HindsightOperationError as exc:
            self._last_error = exc.code
            self._log_failure("status", exc.code, exc)
        except Exception as exc:
            self._last_error = self._error_code(exc)
            self._log_failure("status", self._last_error, exc)
        return self._status_payload(self._last_error or "connection_error", self._status_message(self._last_error))

    def _status_payload(self, status: str, message: str) -> dict[str, Any]:
        return {
            "status": status,
            "configured": self.configured,
            "base_url": self.base_url,
            "bank_id": self.bank_id,
            "message": message,
        }

    @staticmethod
    def _status_message(code: str | None) -> str:
        return {
            "missing_api_key": "Set HINDSIGHT_API_KEY on the backend.",
            "missing_bank_id": "Set HINDSIGHT_BANK_ID to an existing bank.",
            "invalid_api_key": "Hindsight rejected the API key. Check the backend environment configuration.",
            "bank_access_denied": "The API key was rejected for this bank. Check that the key belongs to the configured Hindsight organization and has access to HINDSIGHT_BANK_ID.",
            "credits_exhausted": "The Hindsight account has insufficient credits.",
            "bank_not_found": "The configured bank was not found. Check HINDSIGHT_BANK_ID in Hindsight Cloud.",
            "invalid_request": "Hindsight rejected the request. Check the bank and request details.",
            "retain_not_confirmed": "Hindsight did not confirm that the experience was stored.",
            "connection_error": "Could not reach Hindsight Cloud. Check the network and base URL.",
            "client_initialization_failed": "The Hindsight SDK client could not be initialized.",
        }.get(code, "Hindsight is unavailable. Check the backend configuration and service status.")

    @classmethod
    def message_for(cls, code: str) -> str:
        return cls._status_message(code)

    async def retain(self, *, content: str, context: str, metadata: dict[str, str]) -> None:
        """Retain one narrative using documented SDK arguments."""
        try:
            result = await self._get_client().aretain(
                bank_id=self.bank_id,
                content=content,
                context=context,
                metadata=metadata,
            )
        except HindsightOperationError as exc:
            self._last_error = exc.code
            self._log_failure("retain", exc.code, exc)
            raise
        except Exception as exc:
            code = self._error_code(exc)
            self._last_error = code
            self._log_failure("retain", code, exc)
            raise HindsightOperationError(code) from None
        if not result.success or result.items_count <= 0:
            self._last_error = "retain_not_confirmed"
            logger.warning(
                "Hindsight retain was not confirmed (success=%s, items_count=%s)",
                result.success,
                result.items_count,
            )
            raise HindsightOperationError(self._last_error)
        self._last_error = None

    async def recall(self, query: str) -> list[dict[str, Any]]:
        """Return real recalled memories and batch identifiers found in text."""
        try:
            response = await self._get_client().arecall(bank_id=self.bank_id, query=query, budget="mid")
            self._last_error = None
        except HindsightOperationError as exc:
            self._last_error = exc.code
            self._log_failure("recall", exc.code, exc)
            raise
        except Exception as exc:
            code = self._error_code(exc)
            self._last_error = code
            self._log_failure("recall", code, exc)
            raise HindsightOperationError(code) from None

        memories = []
        for item in response.results:
            text = item.text
            memories.append({
                "text": text,
                "type": getattr(item, "type", None),
                "batch_ids": self.extract_batch_ids(text),
            })
        return memories

    async def reflect(self, *, query: str, context: str = "") -> dict[str, Any]:
        """Ask Hindsight to synthesize an answer grounded in retained memories."""
        try:
            response = await self._get_client().areflect(
                bank_id=self.bank_id,
                query=query,
                context=context,
                budget="mid",
                include_facts=True,
            )
            self._last_error = None
        except HindsightOperationError as exc:
            self._last_error = exc.code
            self._log_failure("reflect", exc.code, exc)
            raise
        except Exception as exc:
            code = self._error_code(exc)
            self._last_error = code
            self._log_failure("reflect", code, exc)
            raise HindsightOperationError(code) from None

        evidence = getattr(response, "based_on", None)
        based_on = []
        if evidence:
            based_on.extend(f"Memory: {item.text}" for item in (evidence.memories or []))
            based_on.extend(f"Mental model: {item.text}" for item in (evidence.mental_models or []))
            based_on.extend(
                f"Directive: {item.name}: {item.content}"
                for item in (evidence.directives or [])
            )
        return {
            "text": response.text,
            "based_on": based_on,
            "batch_ids": self.extract_batch_ids(response.text),
        }

    @staticmethod
    def extract_batch_ids(text: str) -> list[str]:
        """Find explicit `Batch ID: ...` identifiers in recalled text."""
        return list(dict.fromkeys(re.findall(r"\bBatch\s+ID\s*:\s*([A-Za-z0-9_-]+)", text, flags=re.IGNORECASE)))

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None


# One reused SDK client per application process, as recommended by the SDK docs.
hindsight_service = HindsightService()
