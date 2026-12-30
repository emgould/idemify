import asyncio

from agent_framework import tool
from guard import rename


@tool
def rename_item(drive_id: str, item_id: str, name: str) -> str:
    """Simulate a Graph DriveItem rename using the source drive and item IDs."""
    return rename(item_id, name, drive_id=drive_id)


if __name__ == "__main__":
    args = {"drive_id": "drive1", "item_id": "abc", "name": "Graph budget"}
    print(asyncio.run(rename_item.invoke(arguments=args, skip_parsing=True)))
