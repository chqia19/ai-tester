"""Orchestration layer for API Test Case Designer v0."""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any

from .client import AiGenieClient
from .openapi import parse_openapi_spec
from .schema import response_format_schema
from .validator import ValidationResult, validate_suite


@dataclass
class DesignResult:
    """Result of a test case design generation run."""

    suite: dict[str, Any]
    validation: ValidationResult
    integration: dict[str, Any]
    parsed_spec: dict[str, Any]
    credential_info: dict[str, Any]
    canvas_document: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "suite": self.suite,
            "validation": self.validation.to_dict(),
            "integration": self.integration,
            "parsed_spec": self.parsed_spec,
            "credential_info": self.credential_info,
            "canvas_document": self.canvas_document,
        }


class ApiTestCaseDesigner:
    """Generate structured API test case designs from AI Genie integrations."""

    def __init__(self, client: AiGenieClient) -> None:
        self.client = client

    def generate_for_integration(
        self,
        integration_id: str,
        goal: str,
        model: str,
        temperature: float = 0.2,
        save_canvas: bool = False,
    ) -> DesignResult:
        """Generate, validate, and optionally save an API test suite design."""

        integration = self.client.get_integration(integration_id)
        parsed_spec = self.client.get_integration_spec(integration_id)
        credential_info = self._safe_get_credential_info(integration_id)

        openapi_spec_text = self._extract_openapi_spec(integration)
        openapi_model = parse_openapi_spec(openapi_spec_text)

        llm_payload = self._build_llm_payload(
            model=model,
            temperature=temperature,
            integration_id=integration_id,
            goal=goal,
            integration=integration,
            parsed_spec=parsed_spec,
            credential_info=credential_info,
            openapi_spec_text=openapi_spec_text,
        )
        llm_response = self.client.call_llm_node(llm_payload)
        suite = self._extract_suite(llm_response)

        validation = validate_suite(suite, openapi_model)
        canvas_document = None
        if save_canvas:
            canvas_document = self._save_to_canvas(integration_id, suite, validation)

        return DesignResult(
            suite=suite,
            validation=validation,
            integration=integration,
            parsed_spec=parsed_spec,
            credential_info=credential_info,
            canvas_document=canvas_document,
        )

    def _safe_get_credential_info(self, integration_id: str) -> dict[str, Any]:
        try:
            result = self.client.get_credential_info(integration_id)
            return result if isinstance(result, dict) else {"raw": result}
        except Exception as exc:
            return {"available": False, "error": str(exc)}

    def _extract_openapi_spec(self, integration: dict[str, Any]) -> str:
        for key in ("openapiSpec", "openapi_spec", "spec", "specText"):
            value = integration.get(key)
            if isinstance(value, str) and value.strip():
                return value
        raise ValueError("integration response does not contain raw OpenAPI spec text")

    def _build_llm_payload(
        self,
        model: str,
        temperature: float,
        integration_id: str,
        goal: str,
        integration: dict[str, Any],
        parsed_spec: dict[str, Any],
        credential_info: dict[str, Any],
        openapi_spec_text: str,
    ) -> dict[str, Any]:
        system_prompt = (
            "You are an expert API test designer. "
            "Generate structured E2E API test case designs from OpenAPI specs. "
            "Do not execute APIs. Do not invent endpoints that are not present in the OpenAPI spec. "
            "Return only JSON matching the provided schema."
        )
        user_prompt = (
            "Generate API E2E test case designs for this AI Genie integration.\n\n"
            f"Integration ID: {integration_id}\n"
            f"Testing goal: {goal}\n\n"
            "Design requirements:\n"
            "- Cover happy path, negative, auth, boundary, and workflow scenarios when applicable.\n"
            "- Include preconditions, test data requirements, API steps, expected results, and assertions.\n"
            "- Mark cases that need missing test data or human review.\n"
            "- Prefer executable API-level E2E designs, but do not execute anything.\n\n"
            "Integration metadata:\n"
            f"{json.dumps(_compact_json(integration), ensure_ascii=False)}\n\n"
            "Parsed tools/spec view:\n"
            f"{json.dumps(_compact_json(parsed_spec), ensure_ascii=False)}\n\n"
            "Credential info:\n"
            f"{json.dumps(_compact_json(credential_info), ensure_ascii=False)}\n\n"
            "Raw OpenAPI spec:\n"
            f"{openapi_spec_text}"
        )
        return {
            "model": model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": response_format_schema(),
        }

    def _extract_suite(self, llm_response: Any) -> dict[str, Any]:
        if isinstance(llm_response, dict):
            for key in ("data", "output", "result"):
                value = llm_response.get(key)
                parsed = _parse_json_object(value)
                if parsed is not None:
                    return parsed
            parsed = _parse_json_object(llm_response.get("message"))
            if parsed is not None:
                return parsed
            if "suite_name" in llm_response and "test_cases" in llm_response:
                return llm_response
        parsed = _parse_json_object(llm_response)
        if parsed is not None:
            return parsed
        raise ValueError(f"Unable to extract test suite JSON from LLM response: {llm_response!r}")

    def _save_to_canvas(
        self,
        integration_id: str,
        suite: dict[str, Any],
        validation: ValidationResult,
    ) -> dict[str, Any]:
        title = f"API Test Suite - {integration_id}"
        content = (
            f"# {title}\n\n"
            "## Validation\n\n"
            "```json\n"
            f"{json.dumps(validation.to_dict(), ensure_ascii=False, indent=2)}\n"
            "```\n\n"
            "## Test Suite\n\n"
            "```json\n"
            f"{json.dumps(suite, ensure_ascii=False, indent=2)}\n"
            "```\n"
        )
        return self.client.create_canvas_document(title=title, content=content)


def _compact_json(value: Any, limit: int = 80_000) -> Any:
    text = json.dumps(value, ensure_ascii=False, default=str)
    if len(text) <= limit:
        return value
    return {"truncated": True, "preview": text[:limit]}


def _parse_json_object(value: Any) -> dict[str, Any] | None:
    if isinstance(value, dict):
        return value
    if not isinstance(value, str):
        return None
    text = value.strip()
    if text.startswith("```json"):
        text = text.removeprefix("```json").removesuffix("```").strip()
    elif text.startswith("```"):
        text = text.removeprefix("```").removesuffix("```").strip()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None