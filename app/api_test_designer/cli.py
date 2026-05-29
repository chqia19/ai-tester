"""Command line interface for API Test Case Designer v0."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

from .client import AiGenieClient
from .designer import ApiTestCaseDesigner


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="api-test-designer")
    parser.add_argument("--base-url", default=os.getenv("AI_GENIE_BASE_URL", "http://127.0.0.1:8000/api/task-api"))
    parser.add_argument("--token", default=os.getenv("AI_GENIE_TOKEN"))
    parser.add_argument("--timeout", type=float, default=120.0)

    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list-integrations")


    generate_parser = subparsers.add_parser("generate")
    generate_parser.add_argument("--integration-id", required=True)
    generate_parser.add_argument("--goal", required=True)
    generate_parser.add_argument("--model", default="gemini-3-flash-preview")
    generate_parser.add_argument("--temperature", type=float, default=0.2)
    generate_parser.add_argument("--output")
    generate_parser.add_argument("--save-canvas", action="store_true")

    args = parser.parse_args(argv)
    client = AiGenieClient(base_url=args.base_url, token=args.token, timeout=args.timeout)

    if args.command == "list-integrations":
        integrations = client.list_integrations()
        print(json.dumps(integrations, ensure_ascii=False, indent=2))
        return 0

    if args.command == "generate":
        designer = ApiTestCaseDesigner(client)
        result = designer.generate_for_integration(
            integration_id=args.integration_id,
            goal=args.goal,
            model=args.model,
            temperature=args.temperature,
            save_canvas=args.save_canvas,
        )
        payload = result.to_dict()
        output_text = json.dumps(payload, ensure_ascii=False, indent=2)
        if args.output:
            Path(args.output).write_text(output_text, encoding="utf-8")
        else:
            print(output_text)

        if not result.validation.valid:
            print("Generated suite contains validation errors", file=sys.stderr)
            return 2
        return 0

    parser.error(f"unknown command: {args.command}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())