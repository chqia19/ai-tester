"""Deterministic validation for generated API test suites."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from .openapi import OpenApiModel


VALID_CASE_TYPES = {"happy_path", "negative", "auth", "boundary", "workflow"}
VALID_PRIORITIES = {"P0", "P1", "P2", "P3"}
VALID_RISKS = {"low", "medium", "high"}


@dataclass
class ValidationResult:
    """Validation result returned to callers."""

    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    coverage_summary: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "coverage_summary": self.coverage_summary,
        }


def validate_suite(suite: dict[str, Any], openapi_model: OpenApiModel) -> ValidationResult:
    """Validate generated suite against the OpenAPI model."""

    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(suite, dict):
        return ValidationResult(valid=False, errors=["suite must be an object"])

    test_cases = suite.get("test_cases")
    if not isinstance(test_cases, list) or not test_cases:
        errors.append("test_cases must be a non-empty array")
        test_cases = []

    operation_map = openapi_model.operation_map()
    case_type_counter: Counter[str] = Counter()
    seen_case_ids: set[str] = set()
    seen_case_signatures: set[tuple[str, str, str]] = set()

    for index, case in enumerate(test_cases):
        if not isinstance(case, dict):
            errors.append(f"test_cases[{index}] must be an object")
            continue

        case_id = str(case.get("id") or "")
        if not case_id:
            errors.append(f"test_cases[{index}].id is required")
        elif case_id in seen_case_ids:
            errors.append(f"duplicate test case id: {case_id}")
        seen_case_ids.add(case_id)

        case_type = case.get("type")
        if case_type not in VALID_CASE_TYPES:
            errors.append(f"{case_id or index}: invalid type {case_type!r}")
        else:
            case_type_counter[str(case_type)] += 1

        if case.get("priority") not in VALID_PRIORITIES:
            errors.append(f"{case_id or index}: invalid priority {case.get('priority')!r}")
        if case.get("risk") not in VALID_RISKS:
            errors.append(f"{case_id or index}: invalid risk {case.get('risk')!r}")

        steps = case.get("steps")
        if not isinstance(steps, list) or not steps:
            errors.append(f"{case_id or index}: steps must be a non-empty array")
            continue

        for step_index, step in enumerate(steps):
            if not isinstance(step, dict):
                errors.append(f"{case_id or index}: steps[{step_index}] must be an object")
                continue
            method = str(step.get("method") or "").upper()
            path = str(step.get("path") or "")
            if (method, path) not in operation_map:
                errors.append(f"{case_id or index}: unknown operation {method} {path}")
                continue

            operation = operation_map[(method, path)]
            signature = (str(case_type), method, path)
            if signature in seen_case_signatures:
                warnings.append(f"possible duplicate case intent: {case_type} {method} {path}")
            seen_case_signatures.add(signature)

            expected_status = step.get("expected_status")
            if isinstance(expected_status, int) and operation.status_codes:
                if expected_status not in operation.status_codes and not _is_reasonable_negative_status(case_type, expected_status):
                    warnings.append(
                        f"{case_id or index}: expected_status {expected_status} is not declared for {method} {path}"
                    )

            if case_type == "happy_path":
                request_body = step.get("request_body") or {}
                if isinstance(request_body, dict):
                    missing_required = [field for field in operation.required_fields if field not in request_body]
                    if missing_required:
                        warnings.append(
                            f"{case_id or index}: happy_path step {method} {path} may miss required fields: "
                            + ", ".join(missing_required)
                        )

    coverage_summary = {case_type: case_type_counter.get(case_type, 0) for case_type in sorted(VALID_CASE_TYPES)}
    if openapi_model.has_security and coverage_summary.get("auth", 0) == 0:
        warnings.append("OpenAPI spec has security schemes but generated suite has no auth test case")
    if coverage_summary.get("happy_path", 0) == 0:
        warnings.append("generated suite has no happy_path test case")
    if coverage_summary.get("negative", 0) == 0:
        warnings.append("generated suite has no negative test case")

    return ValidationResult(valid=not errors, errors=errors, warnings=warnings, coverage_summary=coverage_summary)


def _is_reasonable_negative_status(case_type: Any, status: int) -> bool:
    if case_type in {"negative", "auth", "boundary"} and 400 <= status <= 499:
        return True
    return False