"""Start a temporary coding sandbox for two editors or exercise it over MCP."""

import argparse
import asyncio
import json
import shlex
import sys
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

from demo import cluster
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = Path(__file__).with_name("server.py").resolve()
START = 'message = "hello"\n'


def command(folder):
    return [sys.executable, str(SERVER), str(folder)]


@asynccontextmanager
async def editor(folder):
    exe, *args = command(folder)
    async with stdio_client(StdioServerParameters(command=exe, args=args)) as pipes:
        async with ClientSession(*pipes) as session:
            await session.initialize()
            assert {t.name for t in (await session.list_tools()).tools} == {
                "begin_edit",
                "finish_edit",
            }

            async def call(tool, **params):
                result = await session.call_tool(tool, params)
                assert not result.isError
                return json.loads(result.content[0].text)

            yield call


async def test(root):
    source = root / "greeting.py"
    async with editor(root / "A") as a, editor(root / "B") as b:
        assert await a("begin_edit") == {"status": "reserved", "source": START}
        assert await b("begin_edit") == {"status": "conflict"}
        assert await b("finish_edit", replacement="blocked") == {
            "status": "no_current_grant"
        }
        assert source.read_text() == START
        updated = 'message = "hello from A"\n'
        assert await a("finish_edit", replacement=updated) == {"status": "saved"}
        assert await b("begin_edit") == {"status": "reserved", "source": updated}
        assert await b("finish_edit") == {"status": "cancelled"}
        assert (await a("begin_edit"))["status"] == "reserved"
        source.write_text("# outside edit\n")
        assert await a("finish_edit", replacement="stale") == {"status": "changed"}
        assert source.read_text() == "# outside edit\n"
        assert (await b("begin_edit"))["status"] == "reserved"
        assert await b("finish_edit", replacement=updated + "# B\n") == {
            "status": "saved"
        }
        assert source.read_text() == updated + "# B\n"
        print(
            "Two stdio clients passed conflict, denied save, handoff, cancel and outside-edit checks"
        )


def show(folder):
    exe, *args = command(folder)
    line = shlex.join([exe, *args])
    print(f"\nEditor {folder.name} — pick one client")
    for cli in ("claude", "codex", "grok"):
        print(f"{cli} mcp add idemify-demo -- {line}")
    print("Antigravity")
    print(
        json.dumps(
            {"mcpServers": {"idemify-demo": {"command": exe, "args": args}}}, indent=2
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--interactive", action="store_true")
    opts = parser.parse_args()
    with cluster() as peers, tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "greeting.py").write_text(START)
        for name, peer in zip(("A", "B"), peers):
            folder = root / name
            folder.mkdir()
            (folder / "gateway.json").write_text(json.dumps(peer))
            if opts.interactive:
                show(folder)
        if opts.interactive:
            input(
                "\nPress Enter after disconnecting both editors to remove the sandbox. "
            )
        else:
            asyncio.run(test(root))
