"""Start via run.py. The trusted launcher chooses the policy, never the tool caller."""
import sys

from mcp.server.fastmcp import Context, FastMCP
from pydantic import BaseModel, StrictBool
from mail_policy import Draft, MailHost

server = FastMCP("Idemify synthetic mail")
host = MailHost(["alex@example.org", "sam@example.org"], sys.argv[1])


class Approval(BaseModel):
    send_once: StrictBool


@server.tool()
async def send_update(to: list[str], cc: list[str], bcc: list[str], ctx: Context) -> str:
    """Simulate one fixed project update. Supply individual bare destination addresses."""
    async def ask(message):
        reply = await ctx.elicit(message=message, schema=Approval)
        return reply.action == "accept" and reply.data is not None and reply.data.send_once

    return await host.send(Draft(tuple(to), tuple(cc), tuple(bcc)), ask)


if __name__ == "__main__":
    server.run(transport="stdio")
