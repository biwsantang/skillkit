#!/usr/bin/env python3
"""Convert legacy evaluation cases into review-required draft suites."""

import argparse
import json
from pathlib import Path


def convert(data):
    if not isinstance(data, dict) or not isinstance(data.get("evals"), list) or not data["evals"]:
        raise ValueError("legacy input must have a nonempty evals list")
    cases = []
    for item in data["evals"]:
        if (
            not isinstance(item, dict)
            or "id" not in item
            or not isinstance(item.get("prompt"), str)
            or not isinstance(item.get("expected_output"), str)
        ):
            raise ValueError("each legacy case needs id, prompt and expected_output")
        # Preserve the entire original item. A maintainer must select activation,
        # fixtures, and deterministic checks. Draft suites cannot be executed.
        cases.append(
            {
                "id": str(item["id"]),
                "prompt": item["prompt"],
                "expected_output": item["expected_output"],
                "legacy": item,
                "review_required": True,
            }
        )
    return {
        "version": 1,
        "review_required": True,
        "skill_name": data.get("skill_name"),
        "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    data = convert(json.loads(args.source.read_text(encoding="utf-8")))
    with args.destination.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
