"""Ask one question from the terminal: python -m agent "How many active customers do we have?" """

import argparse
import asyncio
import logging
import sys
from pathlib import Path

import anthropic

from agent.errors import AgentError
from agent.loop.gateway import ENV_FILE, gateway_tools
from agent.loop.graph import build_graph


async def run(question: str, env_file: Path) -> None:
    claude = anthropic.AsyncAnthropic()
    if not (claude.api_key or claude.auth_token or claude.credentials):
        raise AgentError("No Claude credentials. Run `ant auth login`, or set ANTHROPIC_API_KEY.")
    async with claude, gateway_tools(env_file) as tools:
        graph = build_graph(claude, tools)
        while True:
            reply = (await graph.ainvoke({"question": question}))["reply"]
            print(reply.text)
            if reply.status != "clarify" or not sys.stdin.isatty():
                return
            answer = input("\n> ").strip()
            if not answer:
                return
            # The graph keeps nothing between runs, so the new request carries the exchange.
            question = f"{question}\n\nYou asked: {reply.text}\nMy answer: {answer}"


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python -m agent", description="Ask an analytics question."
    )
    parser.add_argument("question")
    parser.add_argument(
        "--gateway-env",
        type=Path,
        default=ENV_FILE,
        help="gateway settings (default: gateway/.env)",
    )
    args = parser.parse_args()

    logging.basicConfig(stream=sys.stderr, format="%(message)s")
    logging.getLogger("agent").setLevel(logging.INFO)
    try:
        asyncio.run(run(args.question, args.gateway_env))
    except (AgentError, anthropic.APIError) as error:
        sys.exit(f"The agent stopped: {error}")


if __name__ == "__main__":
    main()
