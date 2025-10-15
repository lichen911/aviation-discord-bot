"""Test script for MCP integration"""

import asyncio
import os
import pytest
from dotenv import load_dotenv
from src.utils.langgraph_agent_mcp import LangGraphAgentMCP

@pytest.mark.asyncio
async def test_mcp_agent():
    """Test the MCP-based agent"""
    # Load environment variables
    load_dotenv()

    # Check API key
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("❌ ANTHROPIC_API_KEY not set")
        return

    print("=" * 60)
    print("Testing MCP Integration with Discord Bot")
    print("=" * 60)

    # Get MCP server path
    mcp_server_path = os.getenv(
        "MCP_SERVER_PATH",
        "../aviation-mcp-server/src/aviation_mcp_server/server.py"
    )

    print(f"\n📡 MCP Server Path: {mcp_server_path}")
    print("🔌 Initializing MCP agent...")

    try:
        # Create agent
        agent = LangGraphAgentMCP(mcp_server_path=mcp_server_path)

        # Initialize (connects to MCP)
        await agent.initialize()
        print("✅ MCP agent initialized successfully")

        # Test a simple query
        print("\n🧪 Testing military aircraft query...")
        response = await agent.process_message(
            "What military aircraft are flying right now?",
            thread_id="test"
        )

        print("\n📤 Response:")
        print("-" * 60)
        print(response[:500] if len(response) > 500 else response)
        if len(response) > 500:
            print("\n... (truncated)")
        print("-" * 60)

        # Close connection
        await agent.close()
        print("\n✅ Test completed successfully!")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_mcp_agent())
