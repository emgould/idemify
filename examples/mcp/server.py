from guard import rename
from mcp.server.fastmcp import FastMCP

server = FastMCP("Idemify file example")


@server.tool()
def rename_file(file_id: str, name: str) -> str:
    """Rename a synthetic Drive file if the shared lock is available."""
    return rename(file_id, name)


if __name__ == "__main__":
    server.run(transport="stdio")
