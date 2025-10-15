"""LangGraph-based AI Agent for processing messages with Anthropic Claude and MCP tools via Streamable HTTP"""

import os
from typing import Annotated, TypedDict, Literal, Optional
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langchain_anthropic import ChatAnthropic
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from src.utils.mcp_client_streamable_http import MCPStreamableHTTPClient


class AgentState(TypedDict):
    """State for the agent graph"""
    messages: Annotated[list[BaseMessage], add_messages]


class LangGraphAgentMCPHTTP:
    """Agent that processes messages using LangGraph with Anthropic Claude and MCP tools via HTTP"""

    def __init__(self, mcp_server_url: str, mcp_api_key: Optional[str] = None, checkpointer: AsyncSqliteSaver = None):
        """
        Initialize the LangGraph agent with Anthropic client and MCP tools

        Args:
            mcp_server_url: URL of the MCP server (e.g., http://localhost:8000/mcp)
            mcp_api_key: Optional API key for MCP server authentication
            checkpointer: Optional SQLite checkpointer for conversation persistence
        """
        # Get Anthropic API key from environment
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is not set")

        # Get model configuration from environment (optional)
        model_name = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")

        # Initialize Anthropic chat model
        self.llm = ChatAnthropic(
            api_key=api_key,
            model=model_name,
            temperature=0
        )

        # Initialize MCP client with API key
        self.mcp_client = MCPStreamableHTTPClient(mcp_server_url, api_key=mcp_api_key)
        self.mcp_tools = None

        # System prompt for the bot
        self.system_prompt = """You are an aviation assistant bot with access to both real-time aircraft tracking data and FAA registration database.

You have TWO main tools available:

1. **query_aircraft** - For LIVE aircraft tracking (ADS-B Exchange data):
   - Search by callsign (flight number like UAL123, DAL456)
   - Search by aircraft registration (tail number like N12345) - shows current position
   - Search by aircraft type (like B738 for Boeing 737-800, A320 for Airbus A320)
   - Search by ICAO hex code
   - Search by squawk/transponder code (like 7700 for emergency)
   - Search by location (within a radius of coordinates)
   - View all military aircraft currently tracked
   - View all aircraft with privacy ICAO addresses

2. **query_registration** - For FAA registration database (owner/specs info):
   - Search by N-Number (e.g., "N12345", "100") - shows owner, specs, status
   - Search by serial number
   - Search by Mode S code
   - Returns: owner name, address, aircraft type, manufacturer, year, engine type, status

When users ask about:
- "What's flying now", "track this flight", "where is this aircraft" → Use query_aircraft (live data)
- "Who owns", "registration info", "aircraft specs", "owner of N12345" → Use query_registration (FAA database)

Use both tools together when helpful (e.g., find live position with query_aircraft, then get owner details with query_registration).

Provide helpful, concise responses. Be conversational and friendly, but focus on providing accurate aviation information."""

        # Build the graph
        self.graph = None
        self.checkpointer = checkpointer

    async def initialize(self):
        """Initialize the MCP connection and build the graph"""
        # Connect to MCP server
        await self.mcp_client.connect()

        # Get available tools from MCP
        tools_response = await self.mcp_client.list_tools()
        self.mcp_tools = tools_response.tools

        # Convert MCP tools to Anthropic format
        anthropic_tools = []
        for tool in self.mcp_tools:
            anthropic_tool = {
                "name": tool.name,
                "description": tool.description or "",
                "input_schema": tool.inputSchema
            }
            anthropic_tools.append(anthropic_tool)

        # Bind tools to the LLM
        self.llm_with_tools = self.llm.bind_tools(anthropic_tools)

        # Build the graph
        self.graph = self._build_graph()

    async def close(self):
        """Close the MCP connection"""
        await self.mcp_client.close()

    def _should_continue(self, state: AgentState) -> Literal["tools", "end"]:
        """Determine if we should continue to tools or end"""
        messages = state["messages"]
        last_message = messages[-1]

        # If the LLM makes a tool call, route to tools node
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"
        # Otherwise, end the graph
        return "end"

    async def _call_model(self, state: AgentState) -> dict:
        """Call the model with the current state"""
        messages = state["messages"]

        # Add system message at the beginning if not present
        if not messages or not isinstance(messages[0], AIMessage):
            messages = [HumanMessage(content=self.system_prompt)] + messages

        response = await self.llm_with_tools.ainvoke(messages)
        return {"messages": [response]}

    async def _call_tools(self, state: AgentState) -> dict:
        """Execute tool calls using MCP"""
        messages = state["messages"]
        last_message = messages[-1]

        tool_messages = []

        if hasattr(last_message, "tool_calls"):
            for tool_call in last_message.tool_calls:
                # Call the MCP tool
                try:
                    result = await self.mcp_client.call_tool(
                        tool_call["name"],
                        tool_call["args"]
                    )

                    # Create a tool message with the result
                    tool_message = ToolMessage(
                        content=result,
                        tool_call_id=tool_call["id"]
                    )
                    tool_messages.append(tool_message)

                except Exception as e:
                    # If tool execution fails, return error message
                    error_message = ToolMessage(
                        content=f"Error executing tool: {str(e)}",
                        tool_call_id=tool_call["id"]
                    )
                    tool_messages.append(error_message)

        return {"messages": tool_messages}

    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow"""
        # Create the graph
        workflow = StateGraph(AgentState)

        # Add nodes
        workflow.add_node("agent", self._call_model)
        workflow.add_node("tools", self._call_tools)

        # Add edges
        workflow.add_edge(START, "agent")
        workflow.add_conditional_edges(
            "agent",
            self._should_continue,
            {
                "tools": "tools",
                "end": END
            }
        )
        workflow.add_edge("tools", "agent")

        # Compile with checkpointer if provided
        if self.checkpointer:
            return workflow.compile(checkpointer=self.checkpointer)
        return workflow.compile()

    async def process_message(
        self,
        user_message: str,
        thread_id: str = "default"
    ) -> str:
        """
        Process a user message and return a response

        Args:
            user_message: The user's message
            thread_id: Thread ID for conversation persistence

        Returns:
            The AI's response as a string
        """
        try:
            # Create config with thread_id for persistence
            config = {"configurable": {"thread_id": thread_id}}

            # Create initial state with user message
            initial_state = {
                "messages": [HumanMessage(content=user_message)]
            }

            # Run the graph
            result = await self.graph.ainvoke(initial_state, config)

            # Extract the final message
            messages = result.get("messages", [])
            if messages:
                last_message = messages[-1]
                if hasattr(last_message, "content"):
                    return last_message.content.strip() or "I apologize, but I couldn't generate a response."

            return "I apologize, but I couldn't generate a response."

        except Exception as e:
            error_message = str(e)
            if "authentication" in error_message.lower() or "api_key" in error_message.lower():
                return "Error: Invalid Anthropic API key. Please check your ANTHROPIC_API_KEY environment variable."
            return f"Sorry, I encountered an error: {error_message}"
