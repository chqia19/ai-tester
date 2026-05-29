"""Synchronous AI Genie API client using stdlib urllib."""

from __future__ import annotations

import base64
import json
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urljoin
from urllib.request import Request, urlopen


class AiGenieClientError(RuntimeError):
    """Raised when AI Genie API returns an error."""


class AiGenieClient:
    """Small client for the existing AI Genie user APIs."""

    def __init__(self, base_url: str, token: str | None = None, timeout: float = 60.0) -> None:
        self.base_url = base_url.rstrip("/") + "/"
        self.token = token
        self.timeout = timeout

    def list_integrations(self) -> Any:
        return self.get("api-integrations")

    def get_integration(self, integration_id: str) -> dict[str, Any]:
        return self.get(f"api-integrations/{integration_id}")

    def get_integration_spec(self, integration_id: str) -> dict[str, Any]:
        return self.get(f"api-integrations/{integration_id}/spec")

    def get_credential_info(self, integration_id: str) -> dict[str, Any]:
        return self.get(f"integration-credentials/{integration_id}/info")

    def get_credential_status(self, integration_id: str) -> dict[str, Any]:
        return self.get(f"integration-credentials/{integration_id}")

    def call_llm_node(self, payload: dict[str, Any]) -> Any:
        return self.post("workflow/node/llm", payload)

    def create_canvas_document(self, title: str, content: str) -> dict[str, Any]:
        return self.post("canvas/documents", {"title": title, "content": content})

    def proxy_fetch(self, url: str, method: str = "GET", headers: dict[str, str] | None = None, body: Any = None) -> Any:
        payload = {"url": url, "method": method, "headers": headers or {}, "body": body}
        return self.post("proxy", payload)

    def get(self, path: str) -> Any:
        return self.request("GET", path)

    def post(self, path: str, payload: dict[str, Any]) -> Any:
        return self.request("POST", path, payload)

    def put(self, path: str, payload: dict[str, Any]) -> Any:
        return self.request("PUT", path, payload)

    def delete(self, path: str) -> Any:
        return self.request("DELETE", path)

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        url = urljoin(self.base_url, path.lstrip("/"))
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        request = Request(url, data=body, headers=headers, method=method.upper())
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = response.read()
                content_type = response.headers.get("content-type") or ""
                if "application/json" in content_type:
                    return json.loads(raw.decode("utf-8")) if raw else None
                return raw.decode("utf-8")
        except HTTPError as exc:
            raw_error = exc.read()
            try:
                detail = json.loads(raw_error.decode("utf-8"))
            except Exception:
                detail = raw_error.decode("utf-8", errors="replace")
            raise AiGenieClientError(f"{method} {url} failed with {exc.code}: {detail}") from exc


def decode_proxy_body(proxy_response: dict[str, Any]) -> bytes:
    """Decode `/proxy` response body if it is returned as base64 text."""

    body = proxy_response.get("body")
    if isinstance(body, str):
        return base64.b64decode(body)
    return b""