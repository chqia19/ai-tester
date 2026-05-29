"""OpenAPI parsing helpers for deterministic validation."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Any


HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}


@dataclass(frozen=True)
class ApiOperation:
    """A normalized OpenAPI operation."""

    method: str
    path: str
    operation_id: str | None = None
    summary: str | None = None
    required_fields: tuple[str, ...] = field(default_factory=tuple)
    status_codes: tuple[int, ...] = field(default_factory=tuple)

    @property
    def key(self) -> tuple[str, str]:
        return self.method.upper(), self.path


@dataclass(frozen=True)
class OpenApiModel:
    """Small normalized model extracted from an OpenAPI document."""

    title: str
    version: str
    server_urls: tuple[str, ...]
    has_security: bool
    operations: tuple[ApiOperation, ...]

    def operation_map(self) -> dict[tuple[str, str], ApiOperation]:
        return {operation.key: operation for operation in self.operations}


def parse_openapi_spec(spec_text: str) -> OpenApiModel:
    """Parse YAML or JSON OpenAPI text into a small deterministic model."""

    raw = _load_spec(spec_text)
    info = raw.get("info") or {}
    servers = raw.get("servers") or []
    components = raw.get("components") or {}
    security_schemes = (components.get("securitySchemes") or {}) if isinstance(components, dict) else {}
    root_security = raw.get("security") or []

    operations: list[ApiOperation] = []
    paths = raw.get("paths") or {}
    for path, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue
        for method, operation in path_item.items():
            if method.lower() not in HTTP_METHODS or not isinstance(operation, dict):
                continue
            required_fields = _extract_required_request_fields(operation)
            status_codes = _extract_status_codes(operation)
            operations.append(
                ApiOperation(
                    method=method.upper(),
                    path=path,
                    operation_id=operation.get("operationId"),
                    summary=operation.get("summary") or operation.get("description"),
                    required_fields=tuple(required_fields),
                    status_codes=tuple(status_codes),
                )
            )

    return OpenApiModel(
        title=str(info.get("title") or "Untitled API"),
        version=str(info.get("version") or ""),
        server_urls=tuple(server.get("url") for server in servers if isinstance(server, dict) and server.get("url")),
        has_security=bool(security_schemes or root_security),
        operations=tuple(operations),
    )


def _load_spec(spec_text: str) -> dict[str, Any]:
    try:
        parsed = json.loads(spec_text)
    except json.JSONDecodeError:
        try:
            import yaml
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError(
                "PyYAML is required to parse YAML OpenAPI specs. Install it with `pip install PyYAML`, "
                "or provide the OpenAPI spec as JSON."
            ) from exc
        parsed = yaml.safe_load(spec_text)
    if not isinstance(parsed, dict):
        raise ValueError("OpenAPI spec must be a JSON/YAML object")
    if "openapi" not in parsed and "swagger" not in parsed:
        raise ValueError("OpenAPI spec must contain 'openapi' or 'swagger'")
    return parsed


def _extract_required_request_fields(operation: dict[str, Any]) -> list[str]:
    request_body = operation.get("requestBody") or {}
    content = request_body.get("content") or {}
    for media_type in ("application/json", "application/*+json"):
        media = content.get(media_type)
        if isinstance(media, dict):
            schema = media.get("schema") or {}
            required = schema.get("required") or []
            if isinstance(required, list):
                return [str(item) for item in required]
    return []


def _extract_status_codes(operation: dict[str, Any]) -> list[int]:
    responses = operation.get("responses") or {}
    status_codes: list[int] = []
    for status in responses:
        try:
            status_codes.append(int(status))
        except (TypeError, ValueError):
            continue
    return sorted(status_codes)