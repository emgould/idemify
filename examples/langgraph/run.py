from typing import TypedDict

from guard import rename
from langgraph.graph import END, START, StateGraph


class Edit(TypedDict, total=False):
    file_id: str
    name: str
    outcome: str


def update(state: Edit):
    return {"outcome": rename(state["file_id"], state["name"])}


def defer(state: Edit):
    return {"outcome": "conflict"}


graph = StateGraph(Edit)
graph.add_node("update", update)
graph.add_node("defer", defer)
graph.add_edge(START, "update")
graph.add_conditional_edges(
    "update", lambda s: "defer" if s["outcome"] == "conflict" else END
)
graph.add_edge("defer", END)
app = graph.compile()

if __name__ == "__main__":
    print(app.invoke({"file_id": "abc", "name": "LangGraph budget"})["outcome"])
