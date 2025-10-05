import os

from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langgraph.checkpoint.postgres import PostgresSaver
from dotenv import load_dotenv
load_dotenv()

from langcode.tools import TOOLS
from langcode.prompts import SYSTEM_PROMPT
from langcode.middleware import PlanningMiddleware


tool_interrupt_configs = {
    "edit_file": True,
    "bash_cmd": True
}
middlewares = [PlanningMiddleware()]
middlewares.append(HumanInTheLoopMiddleware(interrupt_on=tool_interrupt_configs))

DB_URI = f"postgresql://{os.environ['PG_USER']}:{os.environ['PG_PASSWD']}@localhost:{os.environ['PG_PORT']}/{os.environ['PG_DB']}?sslmode=disable"
pool = ConnectionPool(
    conninfo=DB_URI,
    kwargs={
        "autocommit": True,
        "row_factory": dict_row
    }
)
checkpointer = PostgresSaver(conn=pool)
# Run setup the first time
# checkpointer.setup()

agent = create_agent(
    model="openai:gpt-5-nano-2025-08-07",
    tools=TOOLS,
    prompt=SYSTEM_PROMPT,
    middleware=middlewares,
    checkpointer=checkpointer,
)

# For LangGraph Studio
agent_no_checkpoint = create_agent(
    model="openai:gpt-5-nano-2025-08-07",
    tools=TOOLS,
    prompt=SYSTEM_PROMPT,
    middleware=middlewares,
)
