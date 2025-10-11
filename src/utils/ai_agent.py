"""AI Agent for processing messages with Anthropic Claude and tool use"""

import os
import json
from anthropic import AsyncAnthropic
from typing import List, Dict, Any
from src.tools import ADSBTool


class AIAgent:
    """Agent that processes messages using Anthropic Claude with ADS-B tool integration"""

    def __init__(self):
        """Initialize the AI agent with Anthropic client and tools"""
        # Get Anthropic API key from environment
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is not set")

        # Get model configuration from environment (optional)
        self.model = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")

        # Initialize Anthropic client
        self.client = AsyncAnthropic(api_key=api_key)

        # Get tool definitions in Anthropic format
        self.tools = [ADSBTool.get_tool_definition()]

        # System prompt for the bot
        self.system_prompt = """You are an aviation assistant bot with access to real-time aircraft data from ADS-B Exchange.

You can help users find information about aircraft currently in flight using the query_aircraft tool. You have access to:
- Search by callsign (flight number like UAL123, DAL456)
- Search by aircraft registration (tail number like N12345)
- Search by aircraft type (like B738 for Boeing 737-800, A320 for Airbus A320)
- Search by ICAO hex code
- Search by squawk/transponder code (like 7700 for emergency)
- Search by location (within a radius of coordinates)
- View all military aircraft currently tracked
- View all aircraft with privacy ICAO addresses

When users ask about flights or aircraft, use the appropriate query to find the information.
Provide helpful, concise responses about the aircraft data. If multiple aircraft are found,
summarize the key information clearly.

Be conversational and friendly, but focus on providing accurate aviation information.

IMPORTANT: When you need to query aircraft data, you MUST use the query_aircraft function/tool."""

    async def process_message(
        self,
        user_message: str,
        conversation_history: List[Dict[str, Any]] = None
    ) -> str:
        """
        Process a user message and return a response

        Args:
            user_message: The user's message
            conversation_history: Optional conversation history for context

        Returns:
            The AI's response as a string
        """
        try:
            # Build messages list from conversation history
            messages = []

            # Add conversation history if available
            if conversation_history:
                messages.extend(conversation_history)

            # Add current user message
            messages.append({
                "role": "user",
                "content": user_message
            })

            # Track if we're in a tool use loop
            max_iterations = 5  # Prevent infinite loops
            iteration = 0

            while iteration < max_iterations:
                iteration += 1

                # Call Anthropic API with tools
                response = await self.client.messages.create(
                    model=self.model,
                    max_tokens=4096,
                    system=self.system_prompt,
                    messages=messages,
                    tools=self.tools,
                )

                # Check if the model wants to use a tool
                if response.stop_reason == "tool_use":
                    # Add assistant's response to messages
                    messages.append({
                        "role": "assistant",
                        "content": response.content
                    })

                    # Process each tool use in the response
                    tool_results = []
                    for content_block in response.content:
                        if content_block.type == "tool_use":
                            tool_name = content_block.name
                            tool_input = content_block.input

                            # Execute the tool
                            if tool_name == "query_aircraft":
                                result = await ADSBTool.execute(**tool_input)
                            else:
                                result = f"Error: Unknown tool {tool_name}"

                            # Add tool result
                            tool_results.append({
                                "type": "tool_result",
                                "tool_use_id": content_block.id,
                                "content": result
                            })

                    # Add tool results to messages
                    messages.append({
                        "role": "user",
                        "content": tool_results
                    })

                    # Continue loop to get the final response after tool use
                    continue
                else:
                    # No more tool calls, extract and return the text response
                    final_response = ""
                    for content_block in response.content:
                        if hasattr(content_block, "text"):
                            final_response += content_block.text

                    return final_response.strip() or "I apologize, but I couldn't generate a response."

            # If we hit max iterations
            return "I apologize, but I reached the maximum number of processing steps. Please try rephrasing your question."

        except Exception as e:
            error_message = str(e)
            if "authentication" in error_message.lower() or "api_key" in error_message.lower():
                return "Error: Invalid Anthropic API key. Please check your ANTHROPIC_API_KEY environment variable."
            return f"Sorry, I encountered an error: {error_message}"
