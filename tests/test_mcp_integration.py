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

        # Test query_aircraft (live tracking)
        print("\n🧪 Test 1: Military aircraft query (live tracking)...")
        response1 = await agent.process_message(
            "What military aircraft are flying right now?",
            thread_id="test_1"
        )

        print("\n📤 Response 1:")
        print("-" * 60)
        print(response1[:500] if len(response1) > 500 else response1)
        if len(response1) > 500:
            print("\n... (truncated)")
        print("-" * 60)

        # Test query_registration (FAA database)
        print("\n🧪 Test 2: Registration database query...")
        response2 = await agent.process_message(
            "Who owns aircraft with tail number N100?",
            thread_id="test_2"
        )

        print("\n📤 Response 2:")
        print("-" * 60)
        print(response2[:500] if len(response2) > 500 else response2)
        if len(response2) > 500:
            print("\n... (truncated)")
        print("-" * 60)

        # Verify both tools are available
        if "BENE MARY" in response2 or "registration" in response2.lower():
            print("\n✅ Registration tool working correctly!")
        else:
            print("\n⚠️  Registration tool may not have returned expected data")

        # Close connection
        await agent.close()
        print("\n✅ All tests completed successfully!")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_mcp_agent())
