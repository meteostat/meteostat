"""
Tool results

Tools return the same ``meta``/``data`` structure as the HTTP API, as
structured content (validated against the response model's schema) and as
JSON text.
"""

import json
from typing import Any

from fastmcp.tools.base import ToolResult
from mcp.types import ToolAnnotations

from meteostat_api.core.models import Response, dump

# All tools only read data
READ_ONLY = ToolAnnotations(
    readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False
)


def output_schema(model: type[Response]) -> dict[str, Any]:
    """
    The output schema of a tool returning a response model
    """
    return model.model_json_schema(mode="serialization")


def result(response: Response) -> ToolResult:
    """
    Convert a core response to a tool result
    """
    payload = dump(response)
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return ToolResult(content=text, structured_content=payload)
