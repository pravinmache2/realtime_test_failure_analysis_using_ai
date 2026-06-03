"""Official Anthropic / MCP filesystem server integration for codebase exploration."""

import os
from pathlib import Path

from agents.mcp import MCPServerStdio, create_static_tool_filter

MCP_PACKAGE = "@modelcontextprotocol/server-filesystem"

# Read-only tools exposed to the failure-analysis agent (see filesystem MCP README).
READONLY_TOOL_NAMES = [
    "read_text_file",
    "read_media_file",
    "read_multiple_files",
    "list_directory",
    "list_directory_with_sizes",
    "directory_tree",
    "search_files",
    "get_file_info",
    "list_allowed_directories",
]

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def get_codebase_root() -> Path:
    """Root directory the filesystem MCP server may access."""
    return Path(os.getenv("CODEBASE_ROOT", PROJECT_ROOT)).resolve()


def filesystem_mcp_stdio_params(root: Path | None = None) -> dict:
    """Stdio launch params for @modelcontextprotocol/server-filesystem."""
    root = (root or get_codebase_root()).resolve()
    return {
        "command": "npx",
        "args": ["-y", MCP_PACKAGE, str(root)],
    }


def create_filesystem_mcp_server(root: Path | None = None) -> MCPServerStdio:
    """Create a read-only filesystem MCP server scoped to the project root."""
    return MCPServerStdio(
        name="Filesystem",
        params=filesystem_mcp_stdio_params(root),
        tool_filter=create_static_tool_filter(allowed_tool_names=READONLY_TOOL_NAMES),
        cache_tools_list=True,
    )
