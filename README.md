# LangCode

An attempt to re-create Claude Code's built-in tools from scratch for a custom AI Agent. The agent is built with LangChain v1.0, utilizing Middlewares for custom state schema and human-in-the-loop.

## Claude Code Tools from scratch

All the tools reside in `src/lang_code/tools.py`
1. **read_file**: Read a file contents
2. **edit_file**: Edit an existing file or create a new file
3. **glob_recursive**: List files or find files matching a pattern recursively with glob
4. **grep_recursive**: Recursively search for a text pattern in files within a directory using grep
5. **bash_cmd**: Execute bash commands safely with an allowed commands list
6. **write_todos**: Write or update todos list to the agent's state (inspired by LangChain's deepagents)
7. **web_fetch**: Fetch the contents of a website
8. **web_search**: Simple web search using Tavily

## Core Features

- Persistent checkpoint with LangChain's PostgresSaver
- Interrupt (human-in-the-loop) for the following tools: edit_file, bash_cmd

## Getting Started

1. Follow the instructions from this link to install uv package: https://github.com/astral-sh/uv

2. Clone the repository:
```bash
git clone https://github.com/PhiDuyAnh/langcode.git
cd langcode
```

3. Install dependencies and create virtual environment with uv:
```bash
uv sync
```

4. Set up your `.env` file to configure the environment variables (for PostgreSQL, API keys, LangSmith, etc.):
```bash
cp .env.example .env
```

### Run the agent in the CLI
```bash
uv run src/lang_code/main.py
```

### Run the agent on LangGraph Studio
```bash
langgraph dev
```