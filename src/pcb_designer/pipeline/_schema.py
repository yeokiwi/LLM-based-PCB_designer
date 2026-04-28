"""Helpers shared across pipeline stages."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel


def pydantic_to_tool_schema(model: type[BaseModel]) -> dict[str, Any]:
    """Render a Pydantic model as a JSON Schema usable by both Anthropic
    and OpenAI tool definitions. ``$defs`` is stripped and ``$ref``s are
    inlined since some providers reject ``$ref`` inside tool inputs.
    """
    schema = model.model_json_schema()
    return _inline_refs(schema)


def _inline_refs(schema: dict[str, Any]) -> dict[str, Any]:
    defs = schema.pop("$defs", {})
    if not defs:
        return schema

    def resolve(node: Any) -> Any:
        if isinstance(node, dict):
            if "$ref" in node and node["$ref"].startswith("#/$defs/"):
                key = node["$ref"].split("/")[-1]
                target = defs.get(key, {})
                resolved = resolve(json.loads(json.dumps(target)))
                for k, v in node.items():
                    if k != "$ref":
                        resolved[k] = v
                return resolved
            return {k: resolve(v) for k, v in node.items()}
        if isinstance(node, list):
            return [resolve(v) for v in node]
        return node

    return resolve(schema)
