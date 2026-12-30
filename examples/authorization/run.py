"""Run from the repository root. Use --interactive for human decisions."""
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client


async def main(interactive):
    answers = iter(["once", "deny", "session", "cancel", "deny"])
    prompts = []

    async def elicit(context, params):
        prompts.append(params.message)
        print(params.message)
        choice = (await asyncio.to_thread(input, "once / session / deny / cancel > ")
                  if interactive else next(answers))
        if choice in ("once", "session"):
            return types.ElicitResult(action="accept", content={"scope": choice})
        return types.ElicitResult(action="cancel" if choice == "cancel" else "decline")

    params = StdioServerParameters(command=sys.executable,
        args=[str(Path(__file__).with_name("server.py"))],
        env={"PYTHONPATH": str(Path("sdk/python").resolve())})
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write, elicitation_callback=elicit) as session:
            await session.initialize()

            async def call(event, action, hour):
                result = await session.call_tool("calendar_action",
                    {"event": event, "action": action, "hour": hour})
                if result.isError:
                    raise RuntimeError("Calendar tool failed")
                value = result.content[0].text
                print(event, action, "→", value)
                return value

            if interactive:
                for ref, hour in [("board", 11), ("board", 12), ("team", 11)]:
                    await call(ref, "reschedule", hour)
                await call("board", "delete", 0)
                return

            assert await call("board", "reschedule", 11) == "moved to 11:00 UTC (once)"
            assert await call("board", "reschedule", 12) == "denied"
            assert await call("board", "read", 0) == "Quarterly Board Review at 11:00 UTC"
            assert await call("board", "reschedule", 12) == "moved to 12:00 UTC (session)"
            assert await call("board", "reschedule", 13) == "moved to 13:00 UTC (saved)"
            assert await call("board", "delete", 0) == "denied"
            assert len(prompts) == 3
            assert await call("team", "reschedule", 11) == "denied"
            assert await call("team", "read", 0) == "Team Planning at 10:00 UTC"
            assert not (await session.call_tool("revoke_permissions", {})).isError
            assert await call("board", "reschedule", 14) == "denied"
            assert len(prompts) == 5
            assert "idemify:calendar/google.com/collections/work/events/board" in prompts[0]
            print("MCP approval checks passed")


if __name__ == "__main__":
    asyncio.run(main("--interactive" in sys.argv))
