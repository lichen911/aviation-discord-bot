"""Discord bot with AI and ADS-B integration"""

import os
import discord
from discord.ext import commands
from dotenv import load_dotenv
from src.utils import AIAgent


class ADSBBot(commands.Bot):
    """Discord bot with AI-powered ADS-B queries"""

    def __init__(self):
        """Initialize the Discord bot"""
        # Set up intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.messages = True

        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=None  # We'll create a custom help command
        )

        # Initialize AI agent
        self.ai_agent = AIAgent()

        # Store conversation histories per channel
        # Format: {channel_id: [message_history]}
        self.conversations = {}

    async def on_ready(self):
        """Called when the bot is ready"""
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
                await message.channel.send("Hi! Ask me anything about aircraft. For example: 'What military aircraft are currently flying?' or 'Show me flights near 40.7128, -74.0060'")
                return

            # Show typing indicator
            async with message.channel.typing():
                # Get conversation history for this channel
                channel_id = message.channel.id
                if channel_id not in self.conversations:
                    self.conversations[channel_id] = []

                # Keep only last 10 messages to avoid context getting too large
                conversation_history = self.conversations[channel_id][-10:]

                # Get AI response
                response = await self.ai_agent.process_message(
                    content,
                    conversation_history
                )

                # Update conversation history
                self.conversations[channel_id].append({
                    "role": "user",
                    "content": content
                })
                self.conversations[channel_id].append({
                    "role": "assistant",
                    "content": response
                })

                # Split long messages (Discord has 2000 char limit)
                if len(response) > 2000:
                    chunks = [response[i:i+1900] for i in range(0, len(response), 1900)]
                    for chunk in chunks:
                        await message.channel.send(chunk)
                else:
                    await message.channel.send(response)

    async def setup_hook(self):
        """Called during bot setup"""
        await self.add_cog(ADSBCommands(self))


class ADSBCommands(commands.Cog):
    """Command handlers for the bot"""

    def __init__(self, bot: ADSBBot):
        self.bot = bot

    @commands.command(name="help")
    async def help_command(self, ctx: commands.Context):
        """Show help information"""
        help_text = """
**ADS-B Aviation Bot** ✈️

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
• Military and privacy aircraft

Just ask naturally - I'll figure out what you need!
        """.format(bot_name=self.bot.user.name)

        embed = discord.Embed(
            title="Help - ADS-B Aviation Bot",
            description=help_text,
            color=discord.Color.blue()
        )
        await ctx.send(embed=embed)

    @commands.command(name="clear")
    async def clear_history(self, ctx: commands.Context):
        """Clear conversation history for this channel"""
        channel_id = ctx.channel.id
        if channel_id in self.bot.conversations:
            del self.bot.conversations[channel_id]
            await ctx.send("✅ Conversation history cleared for this channel.")
        else:
            await ctx.send("No conversation history to clear.")

    @commands.command(name="ping")
    async def ping(self, ctx: commands.Context):
        """Check bot latency"""
        latency = round(self.bot.latency * 1000)
        await ctx.send(f"🏓 Pong! Latency: {latency}ms")


def main():
    """Main entry point for the bot"""
    # Load environment variables
    load_dotenv()

    # Check for required environment variables
    discord_token = os.getenv("DISCORD_TOKEN")

    if not discord_token:
        print("❌ Error: DISCORD_TOKEN environment variable is not set")
        print("Please create a .env file with your Discord bot token")
        return

    # Print Anthropic configuration info
    anthropic_model = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
    anthropic_key_set = "✓" if os.getenv("ANTHROPIC_API_KEY") else "✗"
    print(f"🤖 Using Anthropic Claude API")
    print(f"📦 Model: {anthropic_model}")
    print(f"🔑 API Key: {anthropic_key_set}")
    print()

    # Create and run bot
    bot = ADSBBot()

    try:
        bot.run(discord_token)
    except discord.LoginFailure:
        print("❌ Error: Invalid Discord token")
    except Exception as e:
        print(f"❌ Error starting bot: {e}")


if __name__ == "__main__":
    main()
