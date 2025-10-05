from langchain.agents.middleware import AgentMiddleware

from langcode.state import StateSchema


class PlanningMiddleware(AgentMiddleware):
    state_schema = StateSchema
