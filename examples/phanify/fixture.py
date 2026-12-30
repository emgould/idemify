"""Test-only Phanify stdio double. No access to credentials or Google."""
import json
import os
from mcp.server.fastmcp import FastMCP

server = FastMCP("fixture")
assert "CPS_TOKEN" not in os.environ
sent = None
polls = 0


@server.tool()
def list_agents() -> str:
    return json.dumps({"agents": [{"name": "Fixture", "provider": None}]})


@server.tool()
def create_conversation(agent: str) -> str:
    assert agent == "Fixture"
    return json.dumps({"conversation_id": "chat"})


@server.tool()
def send_message(agent: str, conversation_id: str, message_id: str, message: str, wait_ms: int) -> str:
    global sent
    assert sent is None and agent == "Fixture" and conversation_id == "chat"
    assert '"file_id": "abc"' in message and '"name": "demo.txt"' in message
    sent = message_id
    return json.dumps({"status": "pending", "waiting_for_browser": True})


@server.tool()
def poll_message(agent: str, conversation_id: str, message_id: str, wait_ms: int) -> str:
    global polls
    assert message_id == sent and conversation_id == "chat" and agent == "Fixture"
    polls += 1
    return json.dumps({"status": "completed", "output": {"result": "fixture done"}})


@server.tool()
def close_conversation(agent: str, conversation_id: str) -> str:
    assert polls == 1 and sent
    return json.dumps({"ok": True})


if __name__ == "__main__":
    server.run(transport="stdio")
