import uuid
import json
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from langgraph.types import Command

from langcode.graph import agent

console = Console()

def process_chunk(chunk: dict[str, Any], config: dict[str, Any]):
    if chunk.get("model_request"):
        agent_message = chunk["model_request"]["messages"][0]
        tool_calls = agent_message.tool_calls

        if tool_calls:
            console.print(f"\n[bold dark_red]Assistant[/bold dark_red]:")
            for tool_call in tool_calls:
                console.print(f"🔹 [cyan]Calling tool:[/cyan] [bold]{tool_call["name"]}[/bold]")

        if agent_message.content and not tool_calls:
            console.print(f"\n[bold dark_red]Assistant[/bold dark_red]: {agent_message.content}\n")

    elif chunk.get("tools"):
        if chunk["tools"]["messages"][0].name == "write_todos":
            console.print("\u2514 [bold]Updated to-do list")
            for task in chunk["tools"]["todos"]:
                status = task["status"]
                content = task["content"]
                console.print("⏳" if status == "pending" else "🔄" if status == "in_progress" else "✅", end=" ")
                console.print(content)
        else:
            console.print(f"\u2514 [dim gray100]{chunk["tools"]["messages"][0].content}")

    elif chunk.get("__interrupt__"):
        console.print("\u2514 🛑 [bold red1]Interrupted!")
        action_required = chunk["__interrupt__"][0].value[0]["action_request"]
        console.print(f"[bold]Tool[/bold]: {action_required["action"]}")
        console.print(f"[bold]Arguments[/bold]: {action_required["args"]}\n")

        while True:
            action_to_take = Prompt.ask(
                "[bold cornflower_blue]Action",
                choices=["accept", "response", "edit"],
                default="accept"
            )
            
            try:
                if action_to_take == "accept":
                    for resumed_chunk in agent.stream(Command(resume=[{"type": "accept"}]), config=config):
                        process_chunk(resumed_chunk, config)
                    break
                elif action_to_take == "response":
                    response = Prompt.ask("[bold cornflower_blue]Feedback to the agent").strip()
                    for resumed_chunk in agent.stream(
                        Command(resume=[{"type": "response", "args": f"User interrupted with feedback:\n{response}"}]),
                        config=config
                    ):
                        process_chunk(resumed_chunk, config)
                    break
                elif action_to_take == "edit":
                    edit = Prompt.ask('[bold cornflower_blue]Edit action and arguments as JSON\n(e.g., {"action": "bash_cmd", "args": {"command": ["ls", "-a", "."]}})').strip()
                    try:
                        args = json.loads(edit)
                    except json.JSONDecodeError as e:
                        console.print(f"\u2514 [bold red]Error validating JSON: {str(e)}. Please try again.")
                        continue
                    for resumed_chunk in agent.stream(
                        Command(resume=[{"type": "edit", "args": args}]),
                        config=config
                    ):
                        process_chunk(resumed_chunk, config)
                    break
            except Exception as e:
                console.print(f"❌ [red]Encountered error: {e}. Try again.")
                continue


def stream_agent_interactions(user_input: str, thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    try:
        for chunk in agent.stream(
            {"messages": [{"role": "user", "content": user_input}]},
            config
        ):
            process_chunk(chunk, config)
    except Exception as e:
        console.print(f"❌ [red]Encountered error: {e}")


def welcome_message():
    """Display welcome message."""
    welcome_panel = Panel(
        "[bold white]LangCode[/bold white] [grey62]v0.0.1[/grey62]\n\n"
        "[grey15]An attempt to re-create Claude Code[grey15]\n\n"
        "[grey15]Type '/exit' to quit[grey15]",
        style="dark_orange",
        padding=(1,2),
        expand=False,
    )
    console.print(welcome_panel)


def main():
    welcome_message()
    while True:
        try:
            user_input = Prompt.ask("[bold cornflower_blue]You").strip()

            if user_input.lower() == "/exit":
                console.print("\u2514 [bold]Catch you later!\n")
                break

            stream_agent_interactions(user_input=user_input, thread_id=str(uuid.uuid4()))
        except KeyboardInterrupt:
            console.print("\n\u2514 [bold gold1]Please use '/exit' to quit!")


if __name__ == "__main__":
    main()