"""
run.py — Development entry point for Crispit
Runs the Telegram bot by default.
Use MODE=web to run the Flask web app instead.
"""

import os
from dotenv import load_dotenv

load_dotenv()

MODE = os.getenv("MODE", "bot").lower()

if MODE == "web":
    # Run Flask web app
    from app import create_app
    app = create_app()
    if __name__ == "__main__":
        app.run(debug=True, port=5000)

else:
    # Run Telegram bot (default)
    from app.bot.app import create_app
    from app.config.logging import logger

    if __name__ == "__main__":
        logger.info("🤖 Starting Crispit Telegram Bot...")
        app = create_app()
        logger.info("✅ Bot initialized. Starting polling...")
        app.run_polling(close_loop=False)
