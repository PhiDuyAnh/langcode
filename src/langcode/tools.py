import glob
import subprocess
from pathlib import Path
from typing import Annotated, List, Callable, Any

from natsort import natsorted
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from langcode.state import Todo
from langcode.prompts import WRITE_TODOS_TOOL_DESCRIPTION


# --- File Operations ---

@tool
def read_file(path: str) -> str:
    """
    Use this tool to read the contents of a file. Provide it with the correct path to a file.
    
    Args:
        path (str): Path of the file to be read.
        
    Returns:
        str: The file contents or error messages if the operation failed.
    """
    try:
        file_path = Path(path)
        with open(file_path, "r", encoding="utf-8") as f:
            contents = f.read()
        start_str = f"File contents of {path}:\n"

        if file_path.name.endswith(".py"):
            return start_str + f"```python\n{contents}\n```"
        
        return start_str + contents
    except FileNotFoundError:
        return f"File not found: {path}"
    except Exception as e:
        return f"Error reading file: {str(e)}"


@tool
def edit_file(
    path: str,
    new_text: str,
    old_text: str = "",
    n: int = 0
) -> str:
    """
    Use this tool to edit an existing file or create a new file.
    
    Args:
        path (str): Path of the file to be edited or created.
        new_text (str): The text to insert (replaces old_text if provided).
        old_text (str): The text to be replaced. If empty, creates a new file with new_text as content. Defaults to "".
        n (int): Which occurrence to replace. Defaults to 0.
            - 0: Replace all occurrences (default behavior)
            - 1: Replace only the 1st occurrence
            - 2: Replace only the 2nd occurrence
            - n: Replace only the nth occurrence
    
    Returns:
        str: The message confirming success edition and creation or error messages if the operation failed.

    Examples:
        >>> edit_file("test.txt", "hello", "world", n=0)  # Replace all "world" with "hello"
        >>> edit_file("test.txt", "hello", "world", n=1)  # Replace only 1st "world"
        >>> edit_file("new.txt", "hello")  # Create new file with content "hello"
    """
    try:
        file_path = Path(path)
        # Edit an existing file
        if old_text:
            if file_path.exists(): # First check if the file_path really exists
                with open(file_path, "r", encoding="utf-8") as f:
                    contents = f.read()

                if old_text not in contents:
                    return f"Text not found in file {path}: {old_text}"
                
                if n: # Replace nth occurence
                    parts = contents.split(old_text)
                    contents = old_text.join(parts[:n]) + new_text + old_text.join(parts[n:])
                else: # Replace all occurences
                    contents = contents.replace(old_text, new_text)

                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(contents)
                
                return f"Edited {path} successfully!"
            else:
                return f"The file path {path} does not exist and so couldn't be edited. Please re-check it!"
        # Create new file
        else:
            # If path contains directories then we create them
            directories = file_path.parent
            if directories != Path("."):
                directories.mkdir(parents=True, exist_ok=True)

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(new_text)

            return f"Successfully created {path} and added new_text to the file."
    except Exception as e:
        return f"Error editing file: {str(e)}"


# --- Glob tool ---

@tool
def glob_recursive(pattern: str, directory: str = ".") -> str:
    """
    Use this tool to find files matching a glob pattern recursively.
    
    Args:
        pattern (str): Glob pattern to match files
            - '*.py' - all Python files in directory
            - '**/*.py' - all Python files recursively (searches all subdirectories)
            - 'test_*.py' - files starting with 'test_'
            - '*_config.json' - files ending with '_config.json'
            - '**/*' - all files and folders recursively
        directory (str): Starting directory path (default: current directory '.')
            - '.' - current directory
            - './src' - src folder in current directory
            - '/home/user/project' - absolute path
            - '../parent' - parent directory

    Returns:
        str: All files and directories matched by glob pattern

    # Note:
        - Use '**' to search subdirectories
        - Glob patterns are case-sensitive on Unix/Linux
        - Hidden files (starting with '.') are NOT matched by '*'
        - To match hidden files, use '.*' pattern separately        
    """
    path = Path(directory)
    if not path.exists():
        return f"Directory not found: {directory}"
    search_pattern = path / pattern

    items = []
    for item in glob.glob(str(search_pattern), recursive=True):
        if Path(item).is_dir():
            items.append(f"[DIR] {item}")
        else:
            items.append(f"[FILE] {item}")
    
    if not items:
        return f"No results matched for search pattern {search_pattern}"
    return f"Results of search pattern {search_pattern}:\n{'\n'.join(items)}"


# --- Grep tool ---

class GrepArgs(BaseModel):
    pattern: str = Field(..., description="The regex or substring to search for")
    directory: str = Field(".", description="The directory to recursively search in")
    exclude_dirs: List[str] = Field(default_factory=lambda: [".venv"], description="Directories to exclude from search")
    exclude_files: List[str] = Field(default_factory=list, description="File patterns to exclude from search")


@tool(args_schema=GrepArgs)
def grep_recursive(
    pattern: str,
    directory: str = ".",
    exclude_dirs: List[str] = None, # Pydantic defaults
    exclude_files: List[str] = None # Pydantic defaults
) -> str:
    """
    Use this tool to recursively search for a text pattern in files within a directory using grep.
    
    Args:
        pattern (str): The text or regex pattern to search for. Case-sensitive by default.
        
        directory (str): The directory to search in. Defaults to "." (current directory).
        
        exclude_dirs (List[str], optional): Directories to exclude from search. 
            Defaults to [".venv"] (Pydantic default - excludes virtual environment).
            Common exclusions: [".venv", "node_modules", ".git", "__pycache__", "build", "dist"]
        
        exclude_files (List[str], optional): File patterns to exclude from search.
            Defaults to [] (Pydantic default - no file exclusions).
            Examples: ["*.log", "*.pyc", "*.min.js", ".DS_Store"]
    
    Returns:
        str: Search results
            - If matches found: Returns all matching lines with their file paths
            - If no matches: Returns empty result (no output from grep)
            - If error: Returns error message followed by any partial results

    # Important Notes:
    - Pattern matching is case-sensitive (use regex "(?i)pattern" for case-insensitive)
    - Supports basic regex patterns (grep regex syntax)
    - Times out after 30 seconds for large searches
    - Binary files are automatically skipped by grep
    - Hidden files (starting with .) are included in search
    """
    # Edge cases handling
    if exclude_dirs is None:
        exclude_dirs = [".venv"]
    if exclude_files is None:
        exclude_files = []

    exclude_dir_args = []
    for dir in exclude_dirs:
        exclude_dir_args.append(f"--exclude-dir={dir}")
    
    exclude_file_args = []
    for file in exclude_files:
        exclude_file_args.append(f"--exclude={file}")

    cmd = ["grep", "-r", pattern, directory] + exclude_dir_args + exclude_file_args

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
        )
        result_msg = f"Results of {" ".join(cmd)}:\n{result.stdout}"

        if result.stderr:
            error_msg = f"Error: {result.stderr}\n\n"
            return error_msg + result_msg
        return result_msg
    except subprocess.TimeoutExpired:
        return "Grep command timed out"
    except Exception as e:
        return f"Unexpected error occurred: {str(e)}"
    

# --- Bash tool ---

class BashArgs(BaseModel):
    command: List[str] = Field(
        ...,
        description="Command as a list: ['ls', '-la'] or ['wc', '-l', 'script.py']"
    )
    timeout: int = Field(default=30, description="Timeout for executing bash commands in seconds")


@tool(args_schema=BashArgs)
def bash_cmd(command: List[str], timeout: int = 30) -> str:
    """
    Use this tool to execute allowed bash commands safely (allow list approach).
    
    # Allowed commands:
    ls, bash, cat, find, head, tail, wc, echo, pwd, whoami, date, file, stat, du, df, tree, less,
    more, which, whereis, locate, rm, rmdir, mv, cp, touch, mkdir

    Args:
        command: Command as list (e.g., ['ls', '-la'], ['tree', '.'])
        timeout: Maximum execution time in seconds
    
    Returns:
        Command output or error message
    
    Examples:
        >>> bash_cmd(['ls', '-la'])
        >>> bash_cmd(['find', '.', '-name', '*.py'])
        >>> bash_cmd(['cat', 'README.md'])
        >>> bash_cmd(['wc', '-l', 'script.py'])
    """
    ALLOWED_COMMANDS = {
        'ls', 'bash', 'cat', 'find', 'head', 'tail', 'wc', 'echo',
        'pwd', 'whoami', 'date', 'file', 'stat', 'du', 'df',
        'tree', 'less', 'more', 'which', 'whereis', 'locate',
        'rm', 'rmdir', 'mv', 'cp', 'touch', 'mkdir'
    }

    if not command:
        return "Error: empty command!"

    base_command = command[0]
    if base_command == "grep":
        return "Please use the grep_recursive tool to execute grep commands."
    elif base_command not in ALLOWED_COMMANDS:
        return f"Error: Command '{base_command}' not allowed. Allowed: {', '.join(natsorted(ALLOWED_COMMANDS))}"
    
    if "-rf" in command or "-f" in command:
        return "WARNING: Dangerous flag (-rf/-f) used in bash command. Please refrain from using it."
    
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

        output = result.stdout
        result_msg = output if output else "Command executed successfully (no output)"
        if result.stderr:
            return f"Error: {result.stderr}\n\n" + result_msg
        return result_msg

    except subprocess.TimeoutExpired:
        return f"Error: Command timed out after {timeout} seconds"
    except FileNotFoundError:
        return f"Error: Command '{base_command}' not found on system"
    except Exception as e:
        return f"Unexpected error occurred: {str(e)}"
    

# -- Write todos tool ---

@tool(description=WRITE_TODOS_TOOL_DESCRIPTION)
def write_todos(
    todos: List[Todo],
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command:
    """Create or update a todos list to track tasks that needed to be done."""
    return Command(
        update={
            "todos": todos,
            "messages": [
                ToolMessage(content=f"Updated todos list to {todos}", tool_call_id=tool_call_id)
            ]
        }
    )


TOOLS: List[Callable[..., Any]] = [read_file, edit_file, glob_recursive, grep_recursive, bash_cmd, write_todos]

if __name__ == "__main__":
    print(read_file.func("./state.py"))
    print(edit_file.func(path="./hello_world.py", new_text="print('Hello World')"))
    print(glob_recursive.func(pattern="**/*.py", directory="/home/anhpd/recreate-claude-code"))
    print(grep_recursive.func(pattern="WRITE_TODOS_TOOL_DESCRIPTION"))
    print(bash_cmd.func(command=["rm", "hello_world.py"]))