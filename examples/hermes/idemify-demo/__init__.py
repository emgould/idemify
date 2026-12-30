"""Hermes plugin for the isolated cross-framework example."""

import json

from guard import rename


def handle(params, **kwargs):
    file_id, name = params.get("file_id"), params.get("name")
    if not all(isinstance(v, str) and v.strip() for v in (file_id, name)):
        return json.dumps({"error": "Provide a file ID and a name."})
    return json.dumps({"outcome": rename(file_id, name)})


def register(ctx):
    ctx.register_tool(
        name="idemify_rename",
        toolset="idemify_demo",
        schema={
            "name": "idemify_rename",
            "description": "Rename a synthetic Drive file if the lock is available.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_id": {"type": "string"},
                    "name": {"type": "string"},
                },
                "required": ["file_id", "name"],
                "additionalProperties": False,
            },
        },
        handler=handle,
    )
