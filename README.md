# Aviation Discord Bot

An AI-powered Discord bot that provides both real-time aircraft tracking and FAA registration database information. Ask natural language questions about flights or aircraft ownership, and the bot will use Anthropic's Claude AI to query the appropriate data sources.

## Features

- **AI-Powered Responses**: Uses Anthropic Claude API with LangGraph workflow engine
- **Persistent Conversations**: SQLite-based conversation history that survives bot restarts
- **Dual Data Sources**:
  - **Real-Time Aircraft Tracking**: Live ADS-B data from adsb.lol API
  - **FAA Registration Database**: Static aircraft ownership and specifications

### Real-Time Aircraft Tracking (query_aircraft)
  - Search by flight callsign (e.g., "UAL123", "DAL456")
  - Search by aircraft registration/tail number for current position (e.g., "N12345")
  - Search by aircraft type (e.g., "B738", "A320")
  - Search by location and radius
  - View military aircraft currently flying
  - Search by transponder squawk code (including emergencies - 7700)
  - Privacy ICAO addresses

### FAA Registration Database (query_registration)
  - Search by N-Number/tail number for owner info (e.g., "N12345", "100")
  - Search by aircraft serial number
  - Search by Mode S transponder code
  - Returns: owner name, address, aircraft type, manufacturer, year, engine type, registration status

## Prerequisites

- Python 3.12 or higher
- [uv package manager](https://github.com/astral-sh/uv)
- Anthropic API Key ([Get one here](https://console.anthropic.com/))
- Discord Bot Token ([Create one here](https://discord.com/developers/applications))

## Installation

1. **Clone this repository**:
```bash
cd aviation-discord-bot
```

2. **Install dependencies using uv**:
```bash
uv sync
```

3. **Create a `.env` file based on `.env.example`**:
```bash
cp .env.example .env
```

4. **Edit `.env` and add your credentials**:
```env
DISCORD_TOKEN=your_discord_bot_token_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Optional: Customize model (defaults to claude-3-5-sonnet-20241022)
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
```

## Setting Up Your Discord Bot

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application" and give it a name
3. Go to the "Bot" section and click "Add Bot"
4. Under "Privileged Gateway Intents", enable:
   - Message Content Intent
   - Server Members Intent (optional)
5. Copy the bot token and add it to your `.env` file
6. Go to OAuth2 > URL Generator:
   - Select scopes: `bot`
   - Select bot permissions: `Send Messages`, `Read Messages/View Channels`, `Read Message History`
7. Copy the generated URL and use it to invite the bot to your server

## Running the Bot

### Using the quick start script:
```bash
./run.sh
```

### Or using uv directly:
```bash
uv run main.py
```

### Or activate the virtual environment:
```bash
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
python main.py
```

## Usage

### In Discord:

1. **Mention the bot** in any channel:
```
@BotName What military aircraft are flying right now?
```

2. **Send a Direct Message**:
```
Show me United flight 123
```

3. **Use commands**:
- `!help` - Show help information
- `!ping` - Check bot latency
- `!clear` - Clear conversation history for the channel

### Example Questions:

**Live Tracking Queries:**
- "What military aircraft are flying right now?"
- "Show me flights near New York City"
- "Is there a Boeing 737 with registration N12345 in the air?"
- "What aircraft are squawking 7700?" (emergency code)
- "Show me United flight 1942"
- "Are there any A320s flying near 40.7128, -74.0060 within 50 nautical miles?"

**Registration Database Queries:**
- "Who owns N12345?"
- "Show me registration info for tail number N100"
- "What's the owner of aircraft with Mode S code A004B3?"
- "Tell me about the aircraft with serial number 5334"
- "Is N1000A registered?"
- "What type of aircraft is N12345?"

**Combined Queries (uses both tools):**
- "Find United flight 123 and tell me who owns that plane"
- "Show me military aircraft flying and their registration details"

## Project Structure

```
aviation-discord-bot/
   src/
      __init__.py
      bot.py              # Main Discord bot logic
      tools/
         __init__.py
         adsb_tool.py    # Aviation API integration
      utils/
          __init__.py
          ai_agent.py     # Anthropic Claude AI integration
   main.py                 # Entry point
   pyproject.toml         # Project configuration
   .env.example           # Environment variables template
   README.md             # This file
```

## How It Works

1. **User sends a message** mentioning the bot or in DMs
2. **LangGraph workflow starts** with the user's message
3. **Claude processes** the message with conversation history from SQLite
4. **Decision point**: Does Claude need to use the `query_aircraft` tool?
   - **Yes** → Route to tool node, execute Aviation query, return to Claude
   - **No** → Generate response directly
5. **Claude formats** the final response with aircraft data (if applicable)
6. **State saved** to SQLite database for conversation continuity
7. **Response sent** back to the Discord channel

See [LANGGRAPH_ARCHITECTURE.md](./LANGGRAPH_ARCHITECTURE.md) for detailed architecture documentation.

## API Information

This bot uses the [adsb.lol](https://adsb.lol) API, which provides real-time aircraft tracking data from Aviation receivers worldwide.

### Available Query Types:
- `/v2/callsign/{callsign}` - Search by flight callsign
- `/v2/reg/{registration}` - Search by aircraft registration
- `/v2/type/{aircraft_type}` - Search by aircraft type
- `/v2/icao/{icao_hex}` - Search by ICAO hex code
- `/v2/sqk/{squawk}` - Search by squawk code
- `/v2/lat/{lat}/lon/{lon}/dist/{radius}` - Location-based search
- `/v2/mil` - Military aircraft
- `/v2/pia` - Privacy ICAO addresses

## Available Models

You can configure which Anthropic model to use in your `.env` file:

- **claude-3-5-sonnet-20241022** (default) - Best balance of speed and intelligence
- **claude-3-5-haiku-20241022** - Fastest and most cost-effective
- **claude-3-opus-20240229** - Most capable, slower and more expensive

## Development

### Running in development mode with auto-reload:
```bash
uv run --with watchfiles -- watchfiles 'uv run main.py' src/
```

### Adding new dependencies:
```bash
uv add package-name
```

## Troubleshooting

### Bot doesn't respond to messages:
- Make sure "Message Content Intent" is enabled in Discord Developer Portal
- Verify the bot has permission to read and send messages in the channel

### Anthropic API errors:
- Verify your API key is correct in `.env`
- Check you have credits available in your Anthropic account
- Test your API key at https://console.anthropic.com/

### Environment variable errors:
- Make sure `.env` file exists and contains both Discord token and Anthropic API key
- Don't commit `.env` to version control (it's in `.gitignore`)

### API errors:
- The adsb.lol API is free but may have rate limits
- Check your internet connection
- Some queries may return no results if no matching aircraft are currently in the air

## Contributing

Feel free to open issues or submit pull requests!

## License

MIT

## Architecture

This bot uses **LangGraph** for orchestrating the AI workflow with persistent conversation state:
- State management via LangGraph's StateGraph
- SQLite-based conversation persistence (survives bot restarts)
- Automatic message history management
- Tool execution within the graph workflow

For detailed architecture documentation, see [LANGGRAPH_ARCHITECTURE.md](./LANGGRAPH_ARCHITECTURE.md)

## Acknowledgments

- Aviation data provided by [adsb.lol](https://adsb.lol)
- AI powered by [Anthropic Claude](https://www.anthropic.com/)
- Workflow orchestration by [LangGraph](https://langchain-ai.github.io/langgraph/)
- Built with [discord.py](https://discordpy.readthedocs.io/)
