#!/bin/bash

# Quick start script for ADS-B Discord Bot

echo "🚀 Starting ADS-B Discord Bot..."
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  No .env file found!"
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo ""
    echo "📝 Please edit .env and add your:"
    echo "   - DISCORD_TOKEN"
    echo "   - ANTHROPIC_API_KEY"
    echo ""
    echo "Then run this script again."
    exit 1
fi

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "❌ uv is not installed!"
    echo "Install it with: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

echo "✅ All checks passed!"
echo ""

# Run the bot
uv run main.py
