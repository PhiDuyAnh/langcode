m# LangCode Project - Context for Claude AI Assistant

## Project Overview
**LangCode** is a custom AI coding agent that recreates Claude Code's built-in tools from scratch. It's built using LangChain v1.0 and LangGraph, demonstrating how to create a sophisticated AI agent with:
- Custom tool implementations
- Human-in-the-loop capabilities via middleware
- Persistent state management with PostgreSQL
- Task tracking and planning features

## Core Architecture

### 1. **Agent Framework** (`src/langcode/graph.py`)
- Built with LangChain's `create_agent()` function
- Uses OpenAI's GPT-5-nano model (configurable)
- Two agent variants:
  - `agent`: Full-featured with PostgreSQL checkpointing for CLI
  - `agent_no_checkpoint`: Simplified version for LangGraph Studio
- Middleware stack:
  - `PlanningMiddleware`: Custom state schema support
  - `HumanInTheLoopMiddleware`: Interrupts for `edit_file` and `bash_cmd` tools

### 2. **State Management** (`src/langcode/state.py`)
- Custom state schema extending `AgentState`
- Todo tracking system with:
  - `content`: Task description
  - `status`: "pending" | "in_progress" | "completed"
- State persisted via PostgreSQL with `PostgresSaver` checkpointer

### 3. **Tool Suite** (`src/langcode/tools.py`)
Eight core tools recreating Claude Code functionality:

#### File Operations
1. **`read_file`**: Read file contents with syntax highlighting for Python files
2. **`edit_file`**: Edit existing files or create new ones
   - Supports replacing nth occurrence of text (`n` parameter)
   - Prevents editing non-existent files
   - Auto-creates parent directories for new files

#### Search Tools
3. **`glob_recursive`**: Find files matching glob patterns
   - Supports `**` for recursive search
   - Distinguishes files vs directories in output

4. **`grep_recursive`**: Search text patterns in files
   - Excludes `.venv` by default
   - Configurable directory/file exclusions
   - 30-second timeout for large searches

#### System Operations
5. **`bash_cmd`**: Execute allowed bash commands (whitelist approach)
   - Allowed commands: `ls`, `bash`, `cat`, `find`, `wc`, `tree`, `mkdir`, `rm`, etc.
   - Safety features: blocks `-rf`/`-f` flags, redirects grep to dedicated tool
   - Configurable timeout (default: 30s)

#### Task Management
6. **`write_todos`**: Create/update todo lists
   - Returns `Command` object to update agent state
   - Integrates with custom state schema

#### Web Tools
7. **`web_fetch`**: Fetch and convert web pages to markdown
   - Converts HTML to clean markdown, removes scripts/styles/nav
   - 30s timeout, truncates to 50K chars for context window

8. **`web_search`**: Search the web using Tavily API
   - Configurable results (1-10, default: 5) and topic ("general", "news", "finance")
   - Returns titles, URLs, and relevance-ranked content snippets

### 4. **System Prompts** (`src/langcode/prompts.py`)
- `SYSTEM_PROMPT`: Base agent instructions (prevents parallel tool calling)
- `WRITE_TODOS_TOOL_DESCRIPTION`: Comprehensive todo tool documentation with:
  - When to use/not use guidelines
  - Examples and reasoning
  - Task state management rules
  - Best practices for task tracking

### 5. **CLI Interface** (`src/langcode/main.py`)
Rich terminal interface with:
- Welcome panel showing version
- Color-coded output using `rich` library
- Real-time tool call visualization
- Interactive interrupt handling:
  - `accept`: Proceed with tool execution
  - `response`: Provide feedback to agent
  - `edit`: Modify tool action/arguments via JSON
- Per-conversation thread IDs (UUID-based)

### 6. **Middleware** (`src/langcode/middleware.py`)
- `PlanningMiddleware`: Minimal middleware that adds custom `StateSchema` support
- Enables todo tracking in agent state

## Key Features

### Persistent Checkpointing
- PostgreSQL-based state persistence via `langgraph-checkpoint-postgres`
- Maintains conversation history and todos across sessions
- Requires DB setup: `PG_USER`, `PG_PASSWD`, `PG_PORT`, `PG_DB`

### Human-in-the-Loop
- Interrupts before executing potentially dangerous operations
- Tools requiring approval: `edit_file`, `bash_cmd`
- Three action options during interrupts:
  1. Accept and proceed
  2. Provide corrective feedback
  3. Edit tool parameters directly

### Task Tracking
- Inspired by LangChain's deepagents
- Helps organize complex multi-step tasks
- Guidelines discourage use for trivial (<3 steps) tasks
- Real-time status updates in CLI

## Project Structure
```
recreate-claude-code/
├── src/langcode/
│   ├── tools.py          # 8 core tools implementation
│   ├── graph.py          # Agent creation & configuration
│   ├── state.py          # Custom state schema with todos
│   ├── middleware.py     # Planning middleware
│   ├── prompts.py        # System prompts & tool descriptions
│   └── main.py           # CLI entry point
├── langgraph.json        # LangGraph Studio config
├── pyproject.toml        # Dependencies (uv-managed)
└── README.md             # Setup instructions
```

## Development Setup
1. Install `uv` package manager
2. Clone repo and run `uv sync`
3. Configure `.env` from `.env.example`
4. Run CLI: `uv run src/lang_code/main.py`
5. Run Studio: `langgraph dev`

## Dependencies
Core libraries:
- `langgraph>=1.0.0a3`: Agent orchestration
- `langchain>=1.0.0a10`: Agent framework
- `langchain-openai>=0.3.34`: LLM integration
- `langgraph-checkpoint-postgres>=2.0.24`: State persistence
- `rich>=14.1.0`: Terminal UI
- `natsort>=8.4.0`: Natural sorting for commands
- `python-dotenv>=1.1.1`: Environment config
- `beautifulsoup4>=4.14.2`: HTML parsing for web_fetch
- `markdownify>=1.2.0`: HTML to markdown conversion
- `tavily-python>=0.7.12`: Web search API client

## Assistant Guidelines

### When Working on This Project:
1. **Tool Development**: When adding/modifying tools:
   - Follow existing patterns in `tools.py`
   - Include comprehensive docstrings
   - Handle errors gracefully with informative messages
   - Consider security (e.g., command whitelisting in `bash_cmd`)

2. **State Management**:
   - Extend `StateSchema` in `state.py` for new state fields
   - Update middleware if state schema changes
   - Maintain backward compatibility with checkpoints

3. **Prompts**:
   - Keep `SYSTEM_PROMPT` concise
   - Tool descriptions should include examples and edge cases
   - Document when to use/not use tools (like `WRITE_TODOS_TOOL_DESCRIPTION`)

4. **CLI Enhancements**:
   - Use `rich` library for formatting
   - Maintain consistent color scheme
   - Handle KeyboardInterrupt gracefully

5. **Testing**:
   - Test tools both in CLI and LangGraph Studio
   - Verify interrupt flows work correctly
   - Check PostgreSQL checkpoint persistence

### Key Design Principles:
- **Safety First**: Whitelist approach for bash commands, interrupts for destructive operations
- **User Control**: Human-in-the-loop for critical actions
- **Clarity**: Rich terminal output, clear error messages
- **Modularity**: Clean separation of tools, state, middleware, and UI

### Common Tasks:
- Adding new tools → Update `TOOLS` list in `tools.py`
- Changing LLM → Modify model string in `graph.py`
- Adjusting interrupts → Update `tool_interrupt_configs` in `graph.py`
- Adding state fields → Extend `StateSchema` in `state.py`
- Modifying UI → Edit `main.py` rendering logic

This project serves as a practical example of building a Claude Code-like agent using modern LangChain/LangGraph patterns with emphasis on safety, user control, and extensibility.
