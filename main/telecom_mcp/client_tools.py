import os
import sys
import atexit
from llama_index.tools.mcp import BasicMCPClient, McpToolSpec

# Global client to prevent multiple process spawning
_MCP_CLIENT = None

def cleanup_mcp_client():
    """Closes the MCP client process on exit."""
    global _MCP_CLIENT
    if _MCP_CLIENT:
        print("[INFO] Shutting down MCP client...")
        # Since BasicMCPClient doesn't have a public close(), we rely on process termination
        # but we can set to None to allow garbage collection
        _MCP_CLIENT = None

# Register cleanup handler
atexit.register(cleanup_mcp_client)

async def get_mcp_tools():
    """
    Initializes the MCP Client connecting to the local MCP crawler server
    and returns a list of FunctionTools for the agent.
    """
    global _MCP_CLIENT

    # 1. Resolve the absolute path to your MCP server
    current_dir = os.path.dirname(os.path.abspath(__file__))
    mcp_path = os.path.join(current_dir, "server.py")

    if not os.path.exists(mcp_path):
        raise FileNotFoundError(f"MCP server script not found at {mcp_path}")

    # 2. Singleton Initialization with concurrency safety
    if _MCP_CLIENT is None:
        print("[INFO] Starting new MCP server process...")
        # Crawlers can take minutes, so allow more than the default 30 seconds
        _MCP_CLIENT = BasicMCPClient(
            sys.executable, args=[mcp_path], env=os.environ.copy(), timeout=300
        )

    mcp_spec = McpToolSpec(client=_MCP_CLIENT)

    # Automatically discover tools (async operation)
    mcp_tools = await mcp_spec.to_tool_list_async()

    return mcp_tools
