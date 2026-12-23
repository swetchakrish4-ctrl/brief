"""Safe JSON extraction from LLM text output."""

from __future__ import annotations

import json
import re
from typing import Any

_FENCE_RE = re.compile(r"```(?:json|JSON)?\s*(.*?)```", re.DOTALL)


class JSONExtractionError(ValueError):
    """Raised when a JSON object cannot be extracted from model output."""


def _find_balanced_object(text: str) -> str | None:
    start = text.find("{")
    while start != -1:
        depth = 0
        in_string = False
        escaped = False
        for index in range(start, len(text)):
            char = text[index]
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return text[start : index + 1]
        start = text.find("{", start + 1)
    return None


def extract_json_object(text: str) -> dict[str, Any]:
    """Extract the first JSON object from model output.

    Accepts raw JSON, JSON wrapped in markdown code fences, or JSON surrounded
    by short explanatory text. Raises JSONExtractionError when parsing fails.
    """
    if not isinstance(text, str) or not text.strip():
        raise JSONExtractionError("The model returned an empty response.")

    cleaned = text.lstrip("\ufeff").strip()
    candidates: list[str] = []

    fence_match = _FENCE_RE.search(cleaned)
    if fence_match:
        candidates.append(fence_match.group(1).strip())
    candidates.append(cleaned)

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except (json.JSONDecodeError, ValueError):
            pass
        balanced = _find_balanced_object(candidate)
        if balanced:
            try:
                parsed = json.loads(balanced)
                if isinstance(parsed, dict):
                    return parsed
            except (json.JSONDecodeError, ValueError):
                continue

    raise JSONExtractionError("The model response did not contain valid JSON.")
