import asyncio
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    env = {
        k: v
        for k, v in os.environ.items()
        if k.startswith(("CPS_", "DEMO_", "IDEMIFY_")) or k == "PYTHONPATH"
    }
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(Path(__file__).with_name("server.py"))],
        env=env,
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(
                "rename_file", {"file_id": "abc", "name": "MCP budget"}
            )
            if result.isError:
                raise RuntimeError("MCP tool failed")
            print(result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
