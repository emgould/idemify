"""Real MCP form elicitation with a synthetic outbox. Run from the repository root."""
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client


async def exercise(mode, interactive):
    prompts = []
    answers = iter(["yes", "no", "cancel"])

    async def elicit(context, params):
        prompts.append(params.message)
        print(params.message)
        choice = (await asyncio.to_thread(input, "yes / no / cancel > ")
                  if interactive else next(answers))
        if choice == "yes":
            return types.ElicitResult(action="accept", content={"send_once": True})
        return types.ElicitResult(action="cancel" if choice == "cancel" else "decline")

    params = StdioServerParameters(
        command=sys.executable, args=[str(Path(__file__).with_name("server.py")), mode],
        env={"PYTHONPATH": str(Path("sdk/python").resolve())},
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write, elicitation_callback=elicit) as session:
            await session.initialize()

            async def send(bcc):
                result = await session.call_tool("send_update", {
                    "to": ["alex@example.org"], "cc": ["sam@example.org"], "bcc": bcc,
                })
                if result.isError:
                    raise RuntimeError("Mail tool error")
                value = result.content[0].text
                print(mode, "with outside Bcc" if bcc else "all listed", "→", value)
                return value

            assert await send([]) == "simulated send"
            assert not prompts
            outsider = ["lee@example.net"]
            result = await send(outsider)
            if mode == "reject":
                assert result == "blocked" and not prompts
            else:
                assert len(prompts) == 1 and "Bcc: lee@example.net (not listed)" in prompts[0]
                if not interactive:
                    assert result == "simulated send"
                    assert await send(outsider) == "declined"
                    assert await send(outsider) == "declined"
                    assert len(prompts) == 3


async def main():
    for mode in ("ask", "reject"):
        await exercise(mode, "--interactive" in sys.argv)


if __name__ == "__main__":
    asyncio.run(main())
