from typing import Literal, NotRequired
from typing_extensions import TypedDict

from langchain.agents.middleware import AgentState


class Todo(TypedDict):
    """Todo task to track."""

    content: str
    status: Literal["pending", "in_progress", "completed"]


class StateSchema(AgentState):
    todos: NotRequired[list[Todo]]