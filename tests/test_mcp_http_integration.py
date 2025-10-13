"""Test script for MCP HTTP integration"""

import asyncio
import os
import pytest
from dotenv import load_dotenv
from src.utils.langgraph_agent_mcp_http import LangGraphAgentMCPHTTP

@pytest.mark.asyncio
async def test_mcp_http_agent():
    """Test the HTTP MCP-based agent"""
    # Load environment variables
    load_dotenv()

    # Check API key
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("❌ ANTHROPIC_API_KEY not set")
        return

    print("=" * 60)
    print("Testing HTTP MCP Integration with Discord Bot")
    print("=" * 60)

    # Get MCP server URL and API key
    mcp_server_url = os.getenv("MCP_SERVER_URL", "http://localhost:8000/mcp")
    mcp_api_key = os.getenv("MCP_API_KEY", "adsb-mcp-secret-key-change-in-production")

    print(f"\n🌐 MCP Server URL: {mcp_server_url}")
    print(f"🔐 MCP API Key: {mcp_api_key[:10]}..." if len(mcp_api_key) > 10 else f"🔐 MCP API Key: {mcp_api_key}")
    print("🔌 Initializing HTTP MCP agent...")

    try:
        # Create agent
        agent = LangGraphAgentMCPHTTP(
            mcp_server_url=mcp_server_url,
            mcp_api_key=mcp_api_key
        )

        # Initialize (connects to MCP via HTTP)
        await agent.initialize()
        print("✅ HTTP MCP agent initialized successfully")

        # Test a simple query
        print("\n🧪 Testing military aircraft query...")
        response = await agent.process_message(
            "What military aircraft are flying right now?",
            thread_id="test_http"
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
    asyncio.run(test_mcp_http_agent())
