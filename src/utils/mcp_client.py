"""MCP Client for connecting to the ADS-B MCP server"""

import os
from typing import Optional
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from contextlib import AsyncExitStack


class MCPClientManager:
    """Manager for MCP client connections"""

    def __init__(self, server_script_path: str):
        """
        Initialize the MCP client manager

        Args:
            server_script_path: Path to the MCP server script
        """
        self.server_script_path = os.path.abspath(server_script_path)
        self.server_dir = os.path.dirname(os.path.dirname(os.path.dirname(self.server_script_path)))
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()

    async def connect(self):
        """Connect to the MCP server"""
        if self.session is not None:
            return  # Already connected

        # Set up server parameters for stdio communication
        # Run from the MCP server directory to ensure correct uv environment
        server_params = StdioServerParameters(
            command="bash",
            args=["-c", f"cd {self.server_dir} && uv run aviation-mcp-server"],
            env={**os.environ, "PYTHONUNBUFFERED": "1"},
        )

        # Connect to the server
        stdio_transport = await self.exit_stack.enter_async_context(
            stdio_client(server_params)
        )
        self.read, self.write = stdio_transport

        # Initialize session
        self.session = await self.exit_stack.enter_async_context(
            ClientSession(self.read, self.write)
        )

        # Initialize the session
        await self.session.initialize()

    async def close(self):
        """Close the MCP connection"""
        await self.exit_stack.aclose()
        self.session = None

    async def call_tool(self, tool_name: str, arguments: dict) -> str:
        """
        Call an MCP tool

        Args:
            tool_name: Name of the tool to call
            arguments: Arguments to pass to the tool

        Returns:
            The tool result as a string
        """
        if self.session is None:
            raise RuntimeError("MCP client not connected. Call connect() first.")

        result = await self.session.call_tool(tool_name, arguments)

        # Extract text content from result
        if hasattr(result, 'content') and len(result.content) > 0:
            return result.content[0].text
        return str(result)

    async def list_tools(self):
        """List available tools from the MCP server"""
        if self.session is None:
            raise RuntimeError("MCP client not connected. Call connect() first.")

        return await self.session.list_tools()
