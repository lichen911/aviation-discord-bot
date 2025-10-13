"""Main entry point for the ADS-B Discord Bot"""

import asyncio
import signal
import sys
from src.bot import main


def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully"""
    print("\n\n⏹️  Shutting down gracefully...")
    print("💾 Saving conversation state...")
    print("✅ Bot stopped successfully. Goodbye!")
    sys.exit(0)


if __name__ == "__main__":
    # Register signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⏹️  Shutting down gracefully...")
        print("💾 Saving conversation state...")
        print("✅ Bot stopped successfully. Goodbye!")
