"""Start the web chat: python -m agent.integrations.web"""

import logging
import os
import sys

import uvicorn
from dotenv import load_dotenv
from psycopg.conninfo import make_conninfo

from agent.integrations.web.app import create_app
from agent.loop.knowledge import ROOT


def main() -> None:
    load_dotenv(ROOT / "agent/.env")
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    database_url = os.environ.get("CHAT_DATABASE_URL")
    if not database_url:
        sys.exit("Set CHAT_DATABASE_URL in agent/.env, or run scripts/create_chat_database.sh.")
    # In Docker the same database has another address, and Docker decides who can reach the port.
    # See compose.yml.
    address = {
        "host": os.environ.get("CHAT_DATABASE_HOST"),
        "port": os.environ.get("CHAT_DATABASE_PORT"),
    }
    database_url = make_conninfo(database_url, **{k: v for k, v in address.items() if v})
    port = int(os.environ.get("CHAT_PORT", "8091"))
    print(f"Chat: http://localhost:{port}", file=sys.stderr)
    uvicorn.run(
        create_app(database_url),
        host=os.environ.get("CHAT_HOST", "127.0.0.1"),
        port=port,
        log_level="warning",
        timeout_graceful_shutdown=2,  # a page that follows an answer would hold it open
    )


if __name__ == "__main__":
    main()
