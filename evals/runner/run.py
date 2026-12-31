"""Ask the real agent the questions in evals/ and score its replies.

    uv run --project agent python evals/runner/run.py --suite domains

Every run is kept in Langfuse, with a trace of each question, so that two runs can be compared.
Needs the data, an OpenAI key and Langfuse. It costs a few cents for each question.
"""

import argparse
import asyncio
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from langfuse import Evaluation

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.errors import AgentError  # noqa: E402
from agent.loop.display import as_text  # noqa: E402
from agent.loop.gateway import gateway_tools  # noqa: E402
from agent.loop.knowledge import KNOWLEDGE, list_domains  # noqa: E402
from agent.loop.model import create_models  # noqa: E402
from agent.loop.run import answer  # noqa: E402
from agent.loop.tracing import langfuse  # noqa: E402
from evals.runner.scoring import Fact, facts, missing, moved  # noqa: E402

AT_A_TIME = 2  # the local ClickHouse has two processor cores
NOT_AVAILABLE = "explains_not_available"


@dataclass
class Case:
    id: str  # such as finance.net_profit
    domain: str
    question: str
    expect: dict[str, Any]
    example: str | None = None  # the example that answers it, which the agent does not get to see
    right: list[Fact] = field(default_factory=list)


@dataclass
class Result:
    case: Case
    seconds: float = 0
    status: str = "failed"
    domains: list[str] = field(default_factory=list)
    reply: str = ""
    missing: list[Fact] = field(default_factory=list)
    problem: str = ""  # why the reply is not correct, or why there is none

    @property
    def correct(self) -> bool:
        return not self.problem

    @property
    def outcome(self) -> str:
        return "ok" if self.correct else "FAILED" if self.status == "failed" else "WRONG"


def read_cases(folder: Path, paraphrases: bool) -> list[Case]:
    cases = []
    for path in sorted(folder.glob("*.yaml")):
        content = yaml.safe_load(path.read_text())
        domain = content["domain"]
        if domain not in list_domains():
            sys.exit(f"{path.name}: knowledge/ has no domain {domain}.")
        for case in content["cases"]:
            name = f"{domain}.{case['id']}"
            questions = {name: case["question"]}
            if paraphrases:
                for number, text in enumerate(case.get("paraphrases", []), start=2):
                    questions[f"{name}.{number}"] = text
            cases += [
                Case(id, domain, question, case["expect"], case.get("example"))
                for id, question in questions.items()
            ]
    return cases


async def look_up_answers(cases: list[Case]) -> None:
    """Query the right answers now, because the data changes every day.

    They go through the same gateway as the agent's own queries, so both see the same rows.
    """
    async with gateway_tools() as tools:
        run_sql = next(tool for tool in tools if tool.name == "run_sql")
        for case in cases:
            case.right = []
            for number, sql in enumerate(case.expect.get("answer", [])):
                call = {
                    "type": "tool_call",
                    "id": str(number),
                    "name": run_sql.name,
                    "args": {"sql": sql},
                }
                result = (await run_sql.ainvoke(call)).artifact
                case.right += facts(result["columns"], result["rows"])
            if not case.right and case.expect.get("behavior") != NOT_AVAILABLE:
                raise AgentError(f"{case.id} has no answer to compare with.")


def without_example(case: Case, folder: Path) -> Path:
    """A copy of knowledge/ without the example that holds the answer, and without its link."""
    if case.example is None:
        return KNOWLEDGE
    copy = folder / case.id
    shutil.copytree(KNOWLEDGE, copy)
    (copy / "domains" / case.domain / "examples" / case.example).unlink()
    index = copy / "domains" / case.domain / "INDEX.md"
    lines = index.read_text().splitlines(keepends=True)
    index.write_text("".join(line for line in lines if f"(examples/{case.example})" not in line))
    return copy


async def ask(case: Case, folder: Path) -> Result:
    result = Result(case)
    started = time.monotonic()

    def on_step(step: dict[str, Any]) -> None:
        if step["type"] == "route" and step["status"] == "done":
            result.domains = step["domains"]

    try:
        reply = await answer(
            case.question, on_step=on_step, knowledge=without_example(case, folder)
        )
    except Exception as error:  # one question that fails must not end the others
        result.problem = str(error)
        return result
    finally:
        result.seconds = time.monotonic() - started
    result.status, result.reply = reply.status, as_text(reply.blocks)
    expected = "no_answer" if case.expect.get("behavior") == NOT_AVAILABLE else "answer"
    result.missing = missing(case.right, reply.blocks)
    if result.missing:  # an answer about right now can have moved while the agent worked
        before = case.right
        await look_up_answers([case])
        result.missing = missing(moved(before, case.right), reply.blocks)
    if reply.status != expected:
        result.problem = f"The reply is {reply.status}, not {expected}."
    elif result.missing:
        result.problem = f"Not in the reply: {'; '.join(map(str, result.missing))}."
    return result


def scores(result: Result) -> list[Evaluation]:
    if result.status == "failed":  # without a reply, there is nothing to say about the agent
        return []
    given = [
        Evaluation(
            name="correct", value=result.correct, data_type="BOOLEAN", comment=result.problem
        )
    ]
    # Any domain can say that something is not in the data.
    if result.case.right:
        share = 1 - len(result.missing) / len(result.case.right) if result.status == "answer" else 0
        picked = result.case.domain in result.domains
        given += [
            Evaluation(name="numbers", value=share, comment=f"of {len(result.case.right)}"),
            Evaluation(
                name="domain",
                value=picked,
                data_type="BOOLEAN",
                comment=f"Picked {', '.join(result.domains) or 'none'}",
            ),
        ]
    return given


def run(cases: list[Case], name: str) -> list[Result]:
    """Ask every question and keep the run in Langfuse. The questions are copied there from git."""
    client = langfuse()
    if client is None:
        raise AgentError("Evals are kept in Langfuse. See Run it in agent/README.md.")
    client.create_dataset(name="domains", description="Copied from evals/domains/ at every run")
    for case in cases:
        client.create_dataset_item(
            dataset_name="domains",
            id=case.id,
            input=case.question,
            expected_output=case.expect,
            metadata={"domain": case.domain},
        )
    by_id = {case.id: case for case in cases}
    items = [item for item in client.get_dataset("domains").items if item.id in by_id]
    results: dict[str, Result] = {}

    with tempfile.TemporaryDirectory() as folder:

        async def task(*, item: Any, **_: Any) -> dict[str, Any]:
            result = results[item.id] = await ask(by_id[item.id], Path(folder))
            print(f"{result.outcome:6} {item.id} {result.seconds:.0f}s", flush=True)
            return {"id": item.id, "status": result.status, "reply": result.reply}

        def score(*, output: Any, **_: Any) -> list[Evaluation]:
            return scores(results[output["id"]])

        run = client.run_experiment(
            name=name,
            run_name=name,
            data=items,
            task=task,
            evaluators=[score],
            max_concurrency=AT_A_TIME,
            metadata={**model_names(), "code": code_version()},
        )
    client.flush()
    print(f"\nIn Langfuse: {run.experiment_url}")
    return [results[case.id] for case in cases]


def model_names() -> dict[str, str]:
    models = create_models()
    return {
        "router": models.router.model,
        "analyst": models.analyst.model_name,
        "checkers": ", ".join(checker.model_name for checker in models.checkers),
    }


def code_version() -> str:
    command = ["git", "describe", "--always", "--dirty"]
    return subprocess.run(command, cwd=ROOT, capture_output=True, text=True).stdout.strip()


def report(results: list[Result]) -> None:
    replies = [result for result in results if result.status != "failed"]
    for result in replies:
        if not result.correct:
            print(f"\n{result.case.id}: {result.case.question}\n  {result.problem}")
        if result.case.right and result.case.domain not in result.domains:
            print(f"\n{result.case.id}: picked {', '.join(result.domains) or 'no domain'}")
    routed = [result.case.domain in result.domains for result in replies if result.case.right]
    print(
        f"\n{sum(result.correct for result in replies)} of {len(replies)} replies correct.", end=" "
    )
    print(f"Right domain: {sum(routed)} of {len(routed)}.")
    if failed := [result.problem for result in results if result.status == "failed"]:
        print(f"No reply to {len(failed)} questions, so they are not scored:")
        for problem in dict.fromkeys(failed):  # often the same one each time
            print(f"  {problem}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--suite", choices=["domains"], default="domains")
    parser.add_argument("--only", metavar="TEXT", default="", help="cases with this in their id")
    parser.add_argument("--paraphrases", action="store_true", help="ask these as well")
    parser.add_argument("--name", help="what to call the run in Langfuse (default: the time)")
    args = parser.parse_args()
    load_dotenv(ROOT / "agent/.env")
    cases = read_cases(ROOT / "evals" / args.suite, args.paraphrases)
    cases = [case for case in cases if args.only in case.id]
    if not cases:
        sys.exit("No case has that in its id.")
    try:
        # First, because it is free: a broken query stops the run before it costs anything.
        asyncio.run(look_up_answers(cases))
        results = run(cases, args.name or time.strftime("%Y-%m-%d %H:%M"))
    except AgentError as error:
        sys.exit(f"The run stopped: {error}")
    report(results)
    sys.exit(0 if all(result.correct for result in results) else 1)


if __name__ == "__main__":
    main()
