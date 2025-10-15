# Quick Start Guide

Get your Aviation Discord bot running in 10 minutes!

## Step 1: Get Your API Keys

### Discord Bot Token
1. Visit https://discord.com/developers/applications
2. Click "New Application" → Name it (e.g., "Aviation Bot")
3. Go to "Bot" tab → Click "Add Bot"
4. Enable "Message Content Intent" under Privileged Gateway Intents
5. Click "Reset Token" and copy it (you'll need this)

### Anthropic API Key
1. Visit https://console.anthropic.com/
2. Sign up or log in
3. Go to API Keys section
4. Create a new API key and copy it

## Step 2: Set Up the Bot

```bash
# 1. Navigate to the project
cd aviation-discord-bot

# 2. Install dependencies
uv sync

# 3. Copy the example environment file
cp .env.example .env

# 4. Edit .env with your favorite editor
nano .env  # or use vim, code, etc.
```

Add your tokens:
```env
DISCORD_TOKEN=your_discord_bot_token_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Optional - defaults to claude-3-5-sonnet-20241022
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
```

## Step 3: Invite Bot to Your Server

1. In Discord Developer Portal, go to OAuth2 → URL Generator
2. Select scopes:
   - ✅ `bot`
3. Select permissions:
   - ✅ Send Messages
   - ✅ Read Messages/View Channels
   - ✅ Read Message History
4. Copy the generated URL and open it in your browser
5. Select your server and authorize

## Step 4: Run the Bot

```bash
# Using the quick start script
./run.sh

# OR manually
uv run main.py
```

You should see:
```
🤖 Using Anthropic Claude API
📦 Model: claude-3-5-sonnet-20241022
🔑 API Key: ✓

✅ Logged in as YourBotName (ID: 123456789)
📡 Connected to 1 guild(s)
🤖 Bot is ready!
```

## Step 5: Test It!

In Discord, mention your bot:
```
@YourBotName What military aircraft are flying right now?
```

Or send a DM:
```
Show me Boeing 737s near New York
```

## Example Queries

Try asking:
- "What military aircraft are in the air?"
- "Show me United flight 123"
- "Are there any emergency squawks?" (squawk 7700)
- "What aircraft are near 40.7128, -74.0060?"
- "Show me all A320s currently flying"

## Troubleshooting

### Bot doesn't respond
- Check "Message Content Intent" is enabled in Discord Developer Portal
- Make sure bot has permission to read/send messages in the channel
- Verify your API keys are correct in `.env`
- Try sending a DM instead

### Anthropic API errors
- Verify your API key is correct and active
- Check you have credits available in your Anthropic account
- Ensure the API key has proper permissions

### Environment errors
- Ensure both `DISCORD_TOKEN` and `ANTHROPIC_API_KEY` are in `.env`
- No quotes needed around the values
- No spaces around the `=` sign

### uv not found
```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Model Options

You can use different Anthropic models by changing `ANTHROPIC_MODEL` in `.env`:

- `claude-3-5-sonnet-20241022` - Best balance of speed and intelligence (default)
- `claude-3-5-haiku-20241022` - Fastest and most cost-effective
- `claude-3-opus-20240229` - Most capable, slower and more expensive

## Need Help?

Check the full [README.md](./README.md) for more details!

Happy flying! ✈️
