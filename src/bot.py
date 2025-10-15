"""Discord bot with AI and ADS-B integration via MCP"""

import os
import discord
from discord.ext import commands
from dotenv import load_dotenv
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from src.utils.langgraph_agent_mcp import LangGraphAgentMCP
from src.utils.langgraph_agent_mcp_http import LangGraphAgentMCPHTTP


class AviationBot(commands.Bot):
    """Discord bot with AI-powered aviation tracking and queries"""

    def __init__(self, mcp_config: dict, checkpointer: AsyncSqliteSaver = None):
        """Initialize the Discord bot

        Args:
            mcp_config: MCP configuration dict with 'transport', and either 'server_path' or 'server_url'
            checkpointer: Optional SQLite checkpointer for conversation persistence
        """
        # Set up intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.messages = True

        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=None  # We'll create a custom help command
        )

        # Initialize LangGraph agent with MCP and checkpointer based on transport
        transport = mcp_config.get("transport", "stdio")

        if transport == "http":
            self.ai_agent = LangGraphAgentMCPHTTP(
                mcp_server_url=mcp_config["server_url"],
                mcp_api_key=mcp_config.get("api_key"),
                checkpointer=checkpointer
            )
        else:  # stdio
            self.ai_agent = LangGraphAgentMCP(
                mcp_server_path=mcp_config["server_path"],
                checkpointer=checkpointer
            )

        self.checkpointer = checkpointer
        self._agent_initialized = False
        self.transport = transport

    async def on_ready(self):
        """Called when the bot is ready"""
        # Initialize MCP connection if not already done
        if not self._agent_initialized:
            print(f"🔌 Connecting to MCP server ({self.transport} transport)...")
            await self.ai_agent.initialize()
            self._agent_initialized = True
            print("✅ MCP server connected")

        print(f"✅ Logged in as {self.user} (ID: {self.user.id})")
        print(f"📡 Connected to {len(self.guilds)} guild(s)")
        print("🤖 Bot is ready!")

    async def on_message(self, message: discord.Message):
        """Handle incoming messages"""
        # Ignore messages from the bot itself
        if message.author == self.user:
            return

        # Process commands first
        await self.process_commands(message)

        # Only respond to mentions or DMs
        if self.user.mentioned_in(message) or isinstance(message.channel, discord.DMChannel):
            # Remove the bot mention from the message
            content = message.content.replace(f"<@{self.user.id}>", "").strip()

            if not content:
                await message.channel.send("Hi! I can help with live aircraft tracking and FAA registration data.\n\n**Examples:**\n• 'What military aircraft are flying?'\n• 'Track flight UAL123'\n• 'Who owns N12345?'\n• 'Show me registration info for tail number N100'")
                return

            # Show typing indicator
            async with message.channel.typing():
                # Use channel ID as thread ID for conversation persistence
                thread_id = str(message.channel.id)

                # Get AI response using LangGraph
                response = await self.ai_agent.process_message(
                    content,
                    thread_id=thread_id
                )

                # Split long messages (Discord has 2000 char limit)
                if len(response) > 2000:
                    chunks = [response[i:i+1900] for i in range(0, len(response), 1900)]
                    for chunk in chunks:
                        await message.channel.send(chunk)
                else:
                    await message.channel.send(response)

    async def setup_hook(self):
        """Called during bot setup"""
        await self.add_cog(AviationBotCommands(self))


class AviationBotCommands(commands.Cog):
    """Command handlers for the aviation bot"""

    def __init__(self, bot: AviationBot):
        self.bot = bot

    @commands.command(name="help")
    async def help_command(self, ctx: commands.Context):
        """Show help information"""
        help_text = """
**AI Powered Aviation Bot** ✈️

I'm an AI assistant with access to real-time aircraft data. You can ask me questions about flights and aircraft!

**How to use:**
• Mention me (@{bot_name}) in any channel and ask your question
• Send me a direct message

**Example questions:**
• "What military aircraft are flying right now?"
• "Show me United flight 123"
• "What aircraft are near New York City?"
• "Is there a B737 with registration N12345 in the air?"
• "Show me aircraft squawking 7700 (emergency)"

**Available data:**
• Flight callsigns and routes
• Aircraft type and registration
• Current position, altitude, and speed
• Transponder codes (squawk)
• Military and private aircraft

Just ask naturally - I'll figure out what you need!
        """.format(bot_name=self.bot.user.name)

        embed = discord.Embed(
            title="Help - AI Powered Aviation Bot",
            description=help_text,
            color=discord.Color.blue()
        )
        await ctx.send(embed=embed)

    @commands.command(name="clear")
    async def clear_history(self, ctx: commands.Context):
        """Clear conversation history for this channel"""
        if self.bot.checkpointer:
            # With LangGraph persistence, we can't easily clear a single thread
            # This would require database operations on the checkpointer
            await ctx.send("⚠️ Note: Conversation history is now persisted in the database. Each new conversation naturally starts fresh, but old conversations remain in the database for continuity.")
        else:
            await ctx.send("✅ Conversation history is managed by LangGraph.")

    @commands.command(name="ping")
    async def ping(self, ctx: commands.Context):
        """Check bot latency"""
        latency = round(self.bot.latency * 1000)
        await ctx.send(f"🏓 Pong! Latency: {latency}ms")


async def main():
    """Main entry point for the bot"""
    # Load environment variables
    load_dotenv()

    # Check for required environment variables
    discord_token = os.getenv("DISCORD_TOKEN")

    if not discord_token:
        print("❌ Error: DISCORD_TOKEN environment variable is not set")
        print("Please create a .env file with your Discord bot token")
        return

    # Get MCP transport configuration
    mcp_transport = os.getenv("MCP_TRANSPORT", "http")  # Default to HTTP for POC

    if mcp_transport == "http":
        mcp_server_url = os.getenv("MCP_SERVER_URL", "http://localhost:8000/mcp")
        mcp_api_key = os.getenv("MCP_API_KEY", "adsb-mcp-secret-key-change-in-production")
        mcp_config = {
            "transport": "http",
            "server_url": mcp_server_url,
            "api_key": mcp_api_key
        }
        print("📡 MCP Transport: HTTP")
        print(f"🌐 MCP Server URL: {mcp_server_url}")
        print(f"🔐 MCP API Key: {mcp_api_key[:10]}..." if len(mcp_api_key) > 10 else f"🔐 MCP API Key: {mcp_api_key}")
    else:
        mcp_server_path = os.getenv(
            "MCP_SERVER_PATH",
            "../aviation-mcp-server/src/aviation_mcp_server/server.py"
        )
        mcp_config = {
            "transport": "stdio",
            "server_path": mcp_server_path
        }
        print("📡 MCP Transport: STDIO")
        print(f"📂 MCP Server Path: {mcp_server_path}")

    # Print Anthropic configuration info
    anthropic_model = os.getenv("ANTHROPIC_MODEL")
    anthropic_key_set = "✓" if os.getenv("ANTHROPIC_API_KEY") else "✗"
    print("🤖 Using Anthropic Claude API with LangGraph + MCP")
    print(f"📦 Model: {anthropic_model}")
    print(f"🔑 API Key: {anthropic_key_set}")

    # Initialize SQLite checkpointer for conversation persistence
    db_path = os.getenv("SQLITE_DB_PATH", "conversations.db")
    print(f"💾 Database: {db_path}")
    print()

    async with AsyncSqliteSaver.from_conn_string(db_path) as checkpointer:
        # Create and run bot with MCP and checkpointer
        bot = AviationBot(
            mcp_config=mcp_config,
            checkpointer=checkpointer
        )

        try:
            await bot.start(discord_token)
        except KeyboardInterrupt:
            print("\n👋 Shutting down gracefully...")
        except discord.LoginFailure:
            print("❌ Error: Invalid Discord token")
        except Exception as e:
            print(f"❌ Error starting bot: {e}")
        finally:
            print("🧹 Cleaning up...")
            # Ensure bot is closed properly
            try:
                if not bot.is_closed():
                    await bot.close()
            except Exception as e:
                print(f"⚠️  Error closing bot: {e}")

            # Close MCP connection - suppress errors during shutdown
            if bot._agent_initialized:
                try:
                    await bot.ai_agent.close()
                except (RuntimeError, Exception):
                    # Suppress context manager errors during shutdown
                    # These are expected when cancelling async tasks
                    pass

            print("✅ Shutdown complete")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
