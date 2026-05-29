from __future__ import annotations

import unittest
from typing import Any

from app.api_test_designer.designer import ApiTestCaseDesigner


ORDER_OPENAPI_SPEC = """
{
    "openapi": "3.1.0",
    "info": {
        "title": "Order API",
        "version": "1.0.0"
    },
    "servers": [
        {
            "url": "https://api.example.com"
        }
    ],
    "components": {
        "securitySchemes": {
            "bearerAuth": {
                "type": "http",
                "scheme": "bearer"
            }
        }
    },
    "security": [
        {
            "bearerAuth": []
        }
    ],
    "paths": {
        "/orders": {
            "post": {
                "operationId": "createOrder",
                "summary": "Create an order",
                "requestBody": {
                    "required": true,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "required": [
                                    "customer_id",
                                    "items"
                                ],
                                "properties": {
                                    "customer_id": {
                                        "type": "string"
                                    },
                                    "items": {
                                        "type": "array"
                                    }
                                }
                            }
                        }
                    }
                },
                "responses": {
                    "201": {
                        "description": "Created"
                    },
                    "400": {
                        "description": "Invalid request"
                    },
                    "401": {
                        "description": "Unauthorized"
                    }
                }
            }
        },
        "/orders/{order_id}": {
            "get": {
                "operationId": "getOrder",
                "summary": "Get order detail",
                "responses": {
                    "200": {
                        "description": "OK"
                    },
                    "404": {
                        "description": "Not found"
                    }
                }
            }
        }
    }
}
"""


GENERATED_SUITE = {
    "suite_name": "Order API E2E Test Suite",
    "source_integration_id": "order-api",
    "summary": "Covers order creation, retrieval, validation, authentication, and workflow scenarios.",
    "coverage_summary": {
        "happy_path": 1,
        "negative": 1,
        "auth": 1,
        "boundary": 1,
        "workflow": 1,
    },
    "test_cases": [
        {
            "id": "TC_ORDER_001",
            "title": "Create order successfully",
            "priority": "P0",
            "type": "happy_path",
            "risk": "high",
            "preconditions": ["User has a valid bearer token"],
            "steps": [
                {
                    "name": "Create order",
                    "method": "POST",
                    "path": "/orders",
                    "request_body": {"customer_id": "customer-001", "items": []},
                    "expected_status": 201,
                }
            ],
            "expected_results": ["Order is created"],
            "assertions": [{"target": "$.order_id", "operator": "exists"}],
            "test_data_requirements": ["Existing customer"],
            "automation_readiness": "ready",
            "requires_human_review": False,
        },
        {
            "id": "TC_ORDER_002",
            "title": "Reject missing required fields",
            "priority": "P1",
            "type": "negative",
            "risk": "medium",
            "preconditions": ["User has a valid bearer token"],
            "steps": [
                {
                    "name": "Create order without required fields",
                    "method": "POST",
                    "path": "/orders",
                    "request_body": {},
                    "expected_status": 400,
                }
            ],
            "expected_results": ["API returns validation error"],
            "assertions": [{"target": "$.error", "operator": "exists"}],
            "test_data_requirements": [],
            "automation_readiness": "ready",
            "requires_human_review": False,
        },
        {
            "id": "TC_ORDER_003",
            "title": "Reject unauthenticated create order request",
            "priority": "P0",
            "type": "auth",
            "risk": "high",
            "preconditions": ["No bearer token is provided"],
            "steps": [
                {
                    "name": "Create order without token",
                    "method": "POST",
                    "path": "/orders",
                    "request_body": {"customer_id": "customer-001", "items": []},
                    "expected_status": 401,
                }
            ],
            "expected_results": ["API returns unauthorized"],
            "assertions": [{"target": "$.error", "operator": "exists"}],
            "test_data_requirements": [],
            "automation_readiness": "ready",
            "requires_human_review": False,
        },
        {
            "id": "TC_ORDER_004",
            "title": "Create order with boundary item list",
            "priority": "P2",
            "type": "boundary",
            "risk": "medium",
            "preconditions": ["User has a valid bearer token"],
            "steps": [
                {
                    "name": "Create order with empty items",
                    "method": "POST",
                    "path": "/orders",
                    "request_body": {"customer_id": "customer-001", "items": []},
                    "expected_status": 400,
                }
            ],
            "expected_results": ["API returns validation error for empty items"],
            "assertions": [{"target": "$.error", "operator": "exists"}],
            "test_data_requirements": [],
            "automation_readiness": "needs_human_review",
            "requires_human_review": True,
        },
        {
            "id": "TC_ORDER_005",
            "title": "Create and retrieve order workflow",
            "priority": "P0",
            "type": "workflow",
            "risk": "high",
            "preconditions": ["User has a valid bearer token"],
            "steps": [
                {
                    "name": "Create order",
                    "method": "POST",
                    "path": "/orders",
                    "request_body": {"customer_id": "customer-001", "items": []},
                    "expected_status": 201,
                },
                {
                    "name": "Get order detail",
                    "method": "GET",
                    "path": "/orders/{order_id}",
                    "request_body": {},
                    "expected_status": 200,
                },
            ],
            "expected_results": ["Retrieved order matches created order"],
            "assertions": [{"target": "$.order_id", "operator": "equals", "expected": "created order_id"}],
            "test_data_requirements": ["Order ID captured from create response"],
            "automation_readiness": "ready",
            "requires_human_review": False,
        },
    ],
}


class FakeAiGenieClient:
    def __init__(self) -> None:
        self.llm_payload: dict[str, Any] | None = None
        self.canvas_documents: list[dict[str, str]] = []

    def get_integration(self, integration_id: str) -> dict[str, Any]:
        assert integration_id == "order-api"
        return {
            "id": "order-api",
            "name": "Order API",
            "description": "Order management integration",
            "openapiSpec": ORDER_OPENAPI_SPEC,
        }

    def get_integration_spec(self, integration_id: str) -> dict[str, Any]:
        assert integration_id == "order-api"
        return {
            "title": "Order API",
            "serverBaseUrl": "https://api.example.com",
            "tools": [
                {"name": "createOrder", "method": "POST", "path": "/orders"},
                {"name": "getOrder", "method": "GET", "path": "/orders/{order_id}"},
            ],
        }

    def get_credential_info(self, integration_id: str) -> dict[str, Any]:
        assert integration_id == "order-api"
        return {
            "integration_id": "order-api",
            "require_user_credentials": True,
            "security_schemes": ["bearerAuth"],
        }

    def call_llm_node(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.llm_payload = payload
        return {"data": GENERATED_SUITE}

    def create_canvas_document(self, title: str, content: str) -> dict[str, Any]:
        self.canvas_documents.append({"title": title, "content": content})
        return {"id": "canvas-doc-001", "title": title}


class ApiTestCaseDesignerMainFlowTest(unittest.TestCase):
    def test_generate_for_integration_calls_main_flow_and_saves_canvas(self) -> None:
        client = FakeAiGenieClient()
        designer = ApiTestCaseDesigner(client)  # type: ignore[arg-type]

        result = designer.generate_for_integration(
            integration_id="order-api",
            goal="覆盖订单创建、查询、鉴权失败、参数校验和边界场景",
            model="gemini-3-flash-preview",
            save_canvas=True,
        )

        self.assertEqual(result.suite["suite_name"], "Order API E2E Test Suite")
        self.assertTrue(result.validation.valid)
        self.assertEqual(result.validation.errors, [])
        self.assertEqual(result.validation.coverage_summary["happy_path"], 1)
        self.assertEqual(result.validation.coverage_summary["negative"], 1)
        self.assertEqual(result.validation.coverage_summary["auth"], 1)
        self.assertEqual(result.validation.coverage_summary["boundary"], 1)
        self.assertEqual(result.validation.coverage_summary["workflow"], 1)
        self.assertEqual(result.canvas_document, {"id": "canvas-doc-001", "title": "API Test Suite - order-api"})

        self.assertIsNotNone(client.llm_payload)
        assert client.llm_payload is not None
        self.assertEqual(client.llm_payload["model"], "gemini-3-flash-preview")
        self.assertEqual(client.llm_payload["temperature"], 0.2)
        self.assertEqual(client.llm_payload["response_format"]["type"], "json_schema")
        self.assertIn("OpenAPI spec", client.llm_payload["messages"][1]["content"])
        self.assertIn("order-api", client.llm_payload["messages"][1]["content"])

        self.assertEqual(len(client.canvas_documents), 1)
        self.assertEqual(client.canvas_documents[0]["title"], "API Test Suite - order-api")
        self.assertIn("Order API E2E Test Suite", client.canvas_documents[0]["content"])
        self.assertIn("Validation", client.canvas_documents[0]["content"])

    def test_generate_for_integration_reports_validation_errors_for_unknown_operation(self) -> None:
        client = FakeAiGenieClient()
        invalid_suite = dict(GENERATED_SUITE)
        invalid_case = dict(GENERATED_SUITE["test_cases"][0])
        invalid_case["id"] = "TC_ORDER_INVALID"
        invalid_case["steps"] = [
            {
                "name": "Call unknown operation",
                "method": "DELETE",
                "path": "/orders/{order_id}",
                "request_body": {},
                "expected_status": 204,
            }
        ]
        invalid_suite["test_cases"] = [invalid_case]

        def call_llm_node(payload: dict[str, Any]) -> dict[str, Any]:
            client.llm_payload = payload
            return {"data": invalid_suite}

        client.call_llm_node = call_llm_node  # type: ignore[method-assign]
        designer = ApiTestCaseDesigner(client)  # type: ignore[arg-type]

        result = designer.generate_for_integration(
            integration_id="order-api",
            goal="生成非法接口测试",
            model="gemini-3-flash-preview",
        )

        self.assertFalse(result.validation.valid)
        self.assertIn("unknown operation DELETE /orders/{order_id}", "\n".join(result.validation.errors))
        self.assertIsNone(result.canvas_document)


if __name__ == "__main__":
    unittest.main()