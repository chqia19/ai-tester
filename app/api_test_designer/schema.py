"""JSON schema used to constrain LLM output."""

TEST_SUITE_JSON_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "suite_name": {"type": "string"},
        "source_integration_id": {"type": "string"},
        "summary": {"type": "string"},
        "coverage_summary": {
            "type": "object",
            "properties": {
                "happy_path": {"type": "integer"},
                "negative": {"type": "integer"},
                "auth": {"type": "integer"},
                "boundary": {"type": "integer"},
                "workflow": {"type": "integer"},
            },
            "required": ["happy_path", "negative", "auth", "boundary", "workflow"],
        },
        "test_cases": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "title": {"type": "string"},
                    "priority": {"type": "string", "enum": ["P0", "P1", "P2", "P3"]},
                    "type": {
                        "type": "string",
                        "enum": ["happy_path", "negative", "auth", "boundary", "workflow"],
                    },
                    "risk": {"type": "string", "enum": ["low", "medium", "high"]},
                    "preconditions": {"type": "array", "items": {"type": "string"}},
                    "steps": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "method": {"type": "string"},
                                "path": {"type": "string"},
                                "request_body": {"type": "object"},
                                "expected_status": {"type": "integer"},
                            },
                            "required": ["name", "method", "path", "expected_status"],
                        },
                    },
                    "expected_results": {"type": "array", "items": {"type": "string"}},
                    "assertions": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "target": {"type": "string"},
                                "operator": {"type": "string"},
                                "expected": {},
                            },
                            "required": ["target", "operator"],
                        },
                    },
                    "test_data_requirements": {"type": "array", "items": {"type": "string"}},
                    "automation_readiness": {
                        "type": "string",
                        "enum": ["ready", "needs_test_data", "needs_human_review", "not_automatable"],
                    },
                    "requires_human_review": {"type": "boolean"},
                },
                "required": [
                    "id",
                    "title",
                    "priority",
                    "type",
                    "risk",
                    "preconditions",
                    "steps",
                    "expected_results",
                    "assertions",
                    "automation_readiness",
                    "requires_human_review",
                ],
            },
        },
    },
    "required": ["suite_name", "source_integration_id", "summary", "coverage_summary", "test_cases"],
}


def response_format_schema() -> dict:
    """Return AI Genie LLM node response_format payload."""

    return {
        "type": "json_schema",
        "json_schema": {
            "name": "ApiTestCaseDesign",
            "schema": TEST_SUITE_JSON_SCHEMA,
        },
    }