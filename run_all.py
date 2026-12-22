"""Start the Workshop server with the Telegram long-polling shortcut."""

import os
from threading import Thread
import uvicorn
from elf_union.bot import run_bot


def main() -> None:
    """Run the web server and, when configured, the Telegram bot together."""
    server = uvicorn.Server(uvicorn.Config("elf_union.web:app", host="127.0.0.1", port=8000))
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("Telegram bot is off (TELEGRAM_BOT_TOKEN is not set).")
        server.run()
        return

    web_thread = Thread(target=server.run, name="elf-union-web", daemon=True)
    web_thread.start()
    try:
        run_bot(token)
    except KeyboardInterrupt:
        pass
    finally:
        server.should_exit = True
        web_thread.join(timeout=10)


if __name__ == "__main__":
    main()
