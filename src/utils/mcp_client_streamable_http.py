"""MCP Streamable HTTP Client for connecting to FastMCP servers via HTTP with JSON-RPC (no SSE)"""

import httpx
import json
from typing import Optional, Any
from contextlib import AsyncExitStack


class MCPStreamableHTTPClient:
    """Manager for MCP HTTP client connections using JSON-RPC protocol"""

    def __init__(self, server_url: str, api_key: Optional[str] = None):
        """
        Initialize the MCP HTTP client manager

        Args:
            server_url: URL of the MCP server (e.g., http://localhost:8000/mcp)
            api_key: Optional API key for authentication
        """
        self.server_url = server_url
        self.api_key = api_key
        self.session_id = 0
        self.client: Optional[httpx.AsyncClient] = None
        self.exit_stack = AsyncExitStack()
        self.tools_cache = None

    async def connect(self):
        """Connect to the MCP server via HTTP"""
        if self.client is not None:
            return  # Already connected

        # Create HTTP client with auth headers
        # Note: FastMCP requires text/event-stream in Accept header for streaming responses
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream"
        }
        if self.api_key:
            headers["X-API-Key"] = self.api_key

        self.client = await self.exit_stack.enter_async_context(
            httpx.AsyncClient(
                headers=headers,
                timeout=httpx.Timeout(30.0)
            )
        )

        # Initialize session with the server
        init_response = await self._send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "aviation-discord-bot",
                "version": "1.0.0"
            }
        })

        if "error" in init_response:
            raise RuntimeError(f"Failed to initialize MCP session: {init_response['error']}")

    async def close(self):
        """Close the MCP connection"""
        await self.exit_stack.aclose()
        self.client = None

    async def _send_request(self, method: str, params: Any = None) -> dict:
        """
        Send a JSON-RPC request to the MCP server

        Args:
            method: The JSON-RPC method name
            params: Optional parameters for the method

        Returns:
            The response from the server
        """
        if self.client is None:
            raise RuntimeError("MCP client not connected. Call connect() first.")

        self.session_id += 1

        request_data = {
            "jsonrpc": "2.0",
            "id": self.session_id,
            "method": method
        }

        if params is not None:
            request_data["params"] = params

        try:
            response = await self.client.post(
                self.server_url,
                json=request_data
            )

            response.raise_for_status()

            # Parse response - FastMCP streams JSON-RPC responses
            # Each response comes as a complete JSON object
            response_text = response.text.strip()

            # Debug: print response for troubleshooting
            if not response_text:
                raise RuntimeError(f"Empty response from server. Status: {response.status_code}, Headers: {dict(response.headers)}")

            # Handle streamed format where JSON might be prefixed with "data: "
            if response_text.startswith("data: "):
                # Extract JSON from streaming format
                lines = [line.strip() for line in response_text.split("\n") if line.strip()]
                for line in lines:
                    if line.startswith("data: "):
                        json_str = line[6:]  # Remove "data: " prefix
                        return json.loads(json_str)

            # Otherwise parse as standard JSON
            return json.loads(response_text)

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                raise RuntimeError("Authentication failed: Missing or invalid API key")
            elif e.response.status_code == 403:
                raise RuntimeError("Authentication failed: Invalid API key")
            else:
                raise RuntimeError(f"HTTP error {e.response.status_code}: {e.response.text}")
        except Exception as e:
            raise RuntimeError(f"Error sending request: {str(e)}")

    async def call_tool(self, tool_name: str, arguments: dict) -> str:
        """
        Call an MCP tool

        Args:
            tool_name: Name of the tool to call
            arguments: Arguments to pass to the tool

        Returns:
            The tool result as a string
        """
        if self.client is None:
            raise RuntimeError("MCP client not connected. Call connect() first.")

        response = await self._send_request("tools/call", {
            "name": tool_name,
            "arguments": arguments
        })

        if "error" in response:
            raise RuntimeError(f"Tool call error: {response['error']}")

        result = response.get("result", {})

        # Extract text content from result
        if "content" in result and isinstance(result["content"], list) and len(result["content"]) > 0:
            return result["content"][0].get("text", str(result))

        return str(result)

    async def list_tools(self):
        """List available tools from the MCP server"""
        if self.client is None:
            raise RuntimeError("MCP client not connected. Call connect() first.")

        # Return cached tools if available
        if self.tools_cache is not None:
            return self.tools_cache

        response = await self._send_request("tools/list", {})

        if "error" in response:
            raise RuntimeError(f"Failed to list tools: {response['error']}")

        # Create a simple object to match the expected interface
        class ToolsList:
            def __init__(self, tools_data):
                self.tools = [Tool(t) for t in tools_data.get("result", {}).get("tools", [])]

        class Tool:
            def __init__(self, data):
                self.name = data.get("name")
                self.description = data.get("description")
                self.inputSchema = data.get("inputSchema", {})

        self.tools_cache = ToolsList(response)
        return self.tools_cache
