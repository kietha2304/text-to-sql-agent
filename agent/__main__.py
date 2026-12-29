"""Ask one question from the terminal: python -m agent "What was GMV last month?" """

import argparse
import asyncio
import json
import sys
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv

from agent.errors import AgentError
from agent.loop.display import OPTIONS, as_text
from agent.loop.gateway import ENV_FILE
from agent.loop.history import Turn
from agent.loop.knowledge import ROOT
from agent.loop.run import Step, answer
from agent.loop.tracing import in_conversation


async def run(question: str, env_file: Path) -> None:
    history: list[Turn] = []
    while True:
        steps: dict[str, Step] = {}

        def on_step(step: Step, steps: dict[str, Step] = steps) -> None:
            steps[step["id"]] = step
            if line := describe(step):
                print(line, file=sys.stderr)

        reply = await answer(question, history, on_step, env_file)
        choices = "Please answer:" if reply.status == "clarify" else "To explore next:"
        print(as_text(reply.blocks).replace(OPTIONS, choices))
        if reply.status != "clarify" or not sys.stdin.isatty():
            return
        history.append(
            {"question": question, "blocks": reply.blocks, "steps": list(steps.values())}
        )
        question = input("\n> ").strip()
        if not question:
            return


def describe(step: Step) -> str:
    """One line of progress, or nothing for a step with nothing to say yet."""
    if step["type"] == "call":
        if step["status"] == "running":
            return f"  {step['tool']} {json.dumps(step['input'], ensure_ascii=False)}"
        return f"    error: {step['error']}" if step["status"] == "error" else ""
    if step["status"] == "running":
        return ""
    if step["type"] == "route":
        return f"Domains: {', '.join(step['domains']) or 'none fits'}"
    if step["type"] == "check":
        return f"Check: {step['verdict']}. {step['reason']}"
    return step["text"]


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
    load_dotenv(ROOT / "agent/.env")
    try:
        with in_conversation(uuid4()):
            asyncio.run(run(args.question, args.gateway_env))
    except AgentError as error:
        sys.exit(f"The agent stopped: {error}")


if __name__ == "__main__":
    main()
