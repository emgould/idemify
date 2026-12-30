"""One trusted stdio client per process. No external calendar access."""

from mcp.server.fastmcp import Context, FastMCP
from pydantic import BaseModel, ConfigDict, Field
from policy import Calendar

server = FastMCP("Idemify calendar approval")
calendar = Calendar()


class Approval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scope: str = Field(pattern="^(once|session)$")


@server.tool()
async def calendar_action(event: str, action: str, hour: int, ctx: Context) -> str:
    """Read or reschedule board or team on Jan 12 UTC. Delete is forbidden."""
    async def ask(request):
        reply = await ctx.elicit(message=request.prompt(), schema=Approval)
        if reply.action != "accept" or reply.data is None:
            return "denied"
        return reply.data.scope

    return await calendar.execute("Agent A", event, action, hour, ask)


@server.tool()
async def revoke_permissions() -> str:
    """Clear session grants and invalidate outstanding approvals."""
    calendar.revoke()
    return "revoked"


if __name__ == "__main__":
    server.run(transport="stdio")
