from crewai.tools import tool
from guard import rename


@tool("Rename a Drive file")
def rename_file(file_id: str, name: str) -> str:
    """Rename a synthetic Drive file or report contention without retrying."""
    return rename(file_id, name)


if __name__ == "__main__":
    print(rename_file.run(file_id="abc", name="CrewAI budget"))
