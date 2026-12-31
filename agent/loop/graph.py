"""The agent's workflow, as a LangGraph graph.

pick_domain -> think <-> run_calls      at most MAX_ROUNDS rounds in one attempt
                 |
                 v
            check_answer -> respond
                 |
                 +--> think again       at most MAX_ATTEMPTS attempts

In a round the model reads the results so far and either sends more calls, which run at the same
time, or writes a draft. A separate check decides whether the user gets to see it.

Not every step needs the best model, so each has its own (see Models in model.py):
- pick_domain: a small one that only says yes or no to each domain. It takes less than half a second.
- think: the best one. It plans the queries and writes the reply.
- check_answer: a cheap one reads every draft. If it finds a problem, the best one looks too, and only
  then is the draft rejected: the cheap one rarely misses a mistake, but objects to good drafts.

The graph keeps nothing after the reply. Earlier questions of a chat come in as `history`. What was
found for them is used again while it is still true: if it covers the new question, the first round is
a draft and there is no query at all.
While it runs, it reports each step with the stream writer, so that a user can follow along.
"""

import asyncio
import datetime
import json
import logging
import operator
import time
from collections.abc import Awaitable, Callable, Sequence
from pathlib import Path
from typing import Annotated, Any, Literal, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool, ToolException
from langchain_openai import ChatOpenAI
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode
from langgraph.prebuilt.tool_node import ToolCallRequest, ToolInvocationError
from pydantic import BaseModel, ValidationError

from agent.errors import AgentError
from agent.loop.display import (
    Artifact,
    artifacts,
    is_display,
    is_query_result,
    missing_displays,
    rows_as_text,
    show_chart,
    show_table,
    split_reply,
)
from agent.loop.history import Turn, reusable, with_history
from agent.loop.knowledge import (
    KNOWLEDGE,
    describe_domains,
    fingerprint,
    knowledge_tool,
    load_domains,
)
from agent.loop.model import Models, in_parts, read_reasoning, read_reply, which_are_true
from agent.loop.prompts import (
    ANALYST,
    CHECKER,
    NEEDS_DOMAIN,
    OUT_OF_ROUNDS,
    ROUTER,
    with_knowledge,
)

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
MAX_ROUNDS = 8  # rounds of tool calls in one attempt; after that the model must reply
MAX_PARALLEL = 8  # tool calls running at the same time, to protect the database
KEPT_ROWS = 100  # rows of a result kept with the reply; a longer one cannot be used again later


class Check(BaseModel):
    verdict: Literal["answer", "clarify", "no_answer", "retry"]
    reason: str


class Reply(BaseModel):
    status: Literal["answer", "clarify", "no_answer"]
    blocks: list[Artifact]  # text, charts, tables and options, in the order to show them


class State(TypedDict, total=False):
    question: str
    history: Sequence[Turn]
    earlier: list[Artifact]  # results, charts and tables from the history that are still true
    domains: list[str]  # picked from the index in AGENT.md
    # In parts, from what most questions share to what is only in this one: see in_parts in model.py.
    knowledge: list[str]  # the files every later step starts with
    request: list[str]  # the earlier turns, then the question
    messages: Annotated[list[AnyMessage], operator.add]  # the request and all work on it
    attempts: int  # counting the one under way
    rounds: int  # used in this attempt
    draft: str
    check: Check
    reply: Reply


def build_graph(
    models: Models, gateway_tools: Sequence[BaseTool], knowledge: Path = KNOWLEDGE
) -> CompiledStateGraph:
    tools = [knowledge_tool(knowledge), *gateway_tools, show_chart, show_table]
    free_slot = asyncio.Semaphore(MAX_PARALLEL)

    async def pick_domain(state: State) -> State:
        """Route the request with the index in AGENT.md, then load only what it points to.

        "Today" and "now" are the time of the request, so it says when it was asked. The rows of
        earlier results do not help to pick a domain, so the router does not get them.
        """
        report = get_stream_writer()
        report({"id": "route", "type": "route", "status": "running"})
        now = datetime.datetime.now(datetime.UTC)
        request = f"Asked on {now:%A} {now:%Y-%m-%d} at {now:%H:%M} (UTC).\n\n{state['question']}"
        history = state.get("history", ())
        domains, version = await asyncio.gather(
            needed_domains(with_history(request, history, max_rows=0)),
            asyncio.to_thread(fingerprint, knowledge),
        )
        report(
            {
                "id": "route",
                "type": "route",
                "status": "done",
                "domains": domains,
                # Kept with the turn. They tell a later question whether it can use the results again.
                "version": version,
                "at": now.isoformat(timespec="seconds"),
            }
        )
        earlier = reusable(history, version, now)
        request = with_history(request, history, earlier)
        return {
            "earlier": earlier,
            "domains": domains,
            "knowledge": load_domains(domains, knowledge),
            "request": request,
            "messages": [HumanMessage(in_parts(request))],
            "attempts": 1,
            "rounds": 0,
        }

    async def needed_domains(request: list[str]) -> list[str]:
        """None, if the request is about something else."""
        domains = describe_domains(knowledge)
        index = "\n".join(f"- {name}: {uses}" for name, uses in domains.items())
        claims = {name: NEEDS_DOMAIN.format(name=name, uses=uses) for name, uses in domains.items()}
        text = ROUTER.format(domains=index) + "".join(request)
        return await which_are_true(models.router, text, claims)

    async def think(state: State) -> State:
        """Read the results so far, then ask for more calls or write a draft."""
        step = {"id": f"think-{len(state['messages'])}", "type": "thinking"}
        report = get_stream_writer()
        report({**step, "status": "running"})
        out_of_rounds = state["rounds"] >= MAX_ROUNDS
        added: list[AnyMessage] = [HumanMessage(OUT_OF_ROUNDS)] if out_of_rounds else []
        instructions = ANALYST.format(max_rounds=MAX_ROUNDS)
        message = await models.analyst.bind_tools(
            tools, tool_choice="none" if out_of_rounds else "auto"
        ).ainvoke(
            [
                SystemMessage(in_parts(with_knowledge(instructions, state["knowledge"]))),
                *state["messages"],
                *added,
            ]
        )
        report({**step, "status": "done", "text": read_reasoning(message)})
        added.append(message)
        if message.response_metadata.get("normalized_finish_reason") == "tool_call":
            # Every call needs a result, including one whose arguments could not be read.
            added += [
                ToolMessage(
                    "The arguments are not valid JSON.", tool_call_id=call["id"], status="error"
                )
                for call in message.invalid_tool_calls
            ]
            return {"messages": added, "rounds": state["rounds"] + 1, "draft": ""}
        return {"messages": added, "draft": read_reply(message)}

    async def run_call(
        request: ToolCallRequest, execute: Callable[[ToolCallRequest], Awaitable[ToolMessage]]
    ) -> ToolMessage:
        """Run one call when a slot is free, report it, and give its result an id."""
        call = request.tool_call
        step = {"id": call["id"], "type": "call", "tool": call["name"], "input": call["args"]}
        report = request.runtime.stream_writer
        report({**step, "status": "running"})
        async with free_slot:
            started = time.perf_counter()
            message = await execute(request)
        step["seconds"] = round(time.perf_counter() - started, 2)
        if message.status == "error":
            report({**step, "status": "error", "error": str(message.content)})
            return message
        name_result(message, call_number(request.state["messages"], call["id"]))
        report({**step, "status": "done", "result": preview(message.artifact)})
        return message

    async def check_answer(state: State) -> State:
        """Judge the draft with a separate call that sees only the evidence, not the reasoning."""
        step = {"id": f"check-{state['attempts']}", "type": "check"}
        report = get_stream_writer()
        report({**step, "status": "running"})
        check = await judge(state)
        report({**step, "status": "done", "verdict": check.verdict, "reason": check.reason})
        if check.verdict != "retry":
            return {"check": check}
        feedback = (
            f"A reviewer rejected that draft: {check.reason}\n\nFix this, querying again if needed, "
            f"then write the full reply to the original request. You have {MAX_ROUNDS} new rounds."
        )
        return {
            "check": check,
            "messages": [HumanMessage(feedback)],
            "attempts": state["attempts"] + 1,
            "rounds": 0,
        }

    async def judge(state: State) -> Check:
        if missing := missing_displays(state["draft"], artifacts(state)):
            reason = f"There is no chart or table {', '.join(missing)}. Make it, or leave it out."
            return Check(verdict="retry", reason=reason)
        work = (
            f"\n</request>\n\n"
            f"<tool_calls>\n{describe_tool_calls(state['messages'])}\n</tool_calls>\n\n"
            f"<draft>\n{state['draft']}\n</draft>"
        )
        *turns, question = state["request"]
        evidence = [*turns, question + work]
        evidence[0] = f"<request>\n{evidence[0]}"
        instructions = with_knowledge(CHECKER, state["knowledge"])
        for checker in models.checkers:
            check = await decide(checker, Check, instructions, evidence)
            if check.verdict != "retry":
                break
        return check

    async def decide[Output: BaseModel](
        model: ChatOpenAI, output: type[Output], instructions: list[str], content: list[str]
    ) -> Output:
        """Ask a model for one decision in a fixed format, without tools."""
        decider = model.with_structured_output(output, method="json_schema", include_raw=True)
        messages = [SystemMessage(in_parts(instructions)), HumanMessage(in_parts(content))]
        try:
            answer = await decider.ainvoke(messages)
        except ValidationError as error:  # the reply was cut off in the middle of its JSON
            raise AgentError("The model stopped before finishing a decision.") from error
        if answer["parsed"] is None:
            raise AgentError("The model did not give a decision.") from answer["parsing_error"]
        return answer["parsed"]

    graph = StateGraph(State)
    graph.add_node(pick_domain)
    graph.add_node(think)
    graph.add_node(
        "run_calls",
        ToolNode(tools, handle_tool_errors=readable_error, awrap_tool_call=run_call),
    )
    graph.add_node(check_answer)
    graph.add_node(respond)
    graph.add_edge(START, "pick_domain")
    graph.add_edge("pick_domain", "think")
    graph.add_conditional_edges("think", run_or_check)
    graph.add_edge("run_calls", "think")
    graph.add_conditional_edges("check_answer", retry_or_respond)
    graph.add_edge("respond", END)
    most_steps = 3 + MAX_ATTEMPTS * (2 * MAX_ROUNDS + 2)
    return graph.compile().with_config(recursion_limit=most_steps)


def run_or_check(state: State) -> Literal["run_calls", "check_answer"]:
    return "check_answer" if state["draft"] else "run_calls"


def retry_or_respond(state: State) -> Literal["think", "respond"]:
    if state["check"].verdict == "retry" and state["attempts"] <= MAX_ATTEMPTS:
        return "think"
    return "respond"


def respond(state: State) -> State:
    check = state["check"]
    if check.verdict == "retry":
        # Out of attempts. Do not show the draft: it failed its check.
        text = (
            f"I could not get an answer I trust after {MAX_ATTEMPTS} attempts. "
            f"The last check found this problem: {check.reason}"
        )
        return {"reply": Reply(status="no_answer", blocks=[{"type": "text", "text": text}])}
    displays = [found for found in artifacts(state) if is_display(found)]
    return {"reply": Reply(status=check.verdict, blocks=split_reply(state["draft"], displays))}


def readable_error(error: ToolException | ToolInvocationError | ValueError) -> str:
    """Errors the model can fix. Any other, such as a gateway that has stopped, ends the run."""
    return str(error)


def call_number(messages: Sequence[AnyMessage], call_id: str) -> int:
    ids = [call["id"] for m in messages if isinstance(m, AIMessage) for call in m.tool_calls]
    return len(ids) - ids[::-1].index(call_id)


def name_result(message: ToolMessage, number: int) -> None:
    """Give a query result or display an id, and tell the model what it is.

    The model gets the rows without the SQL a metric became. That is often most of a result, and the
    index already says what the metric counts.
    """
    if is_query_result(message.artifact):
        message.artifact = {"id": f"r{number}", **message.artifact}
        message.content = f"Result r{number}:\n{rows_as_text(message.artifact)}"
    elif is_display(message.artifact):
        message.artifact = {"id": f"d{number}", **message.artifact}
        message.content = f"Ready. Put [[d{number}]] on a line of its own where it should appear."


def preview(artifact: Any) -> Artifact | None:
    """What is kept of a query result: for the user to look at, and for later questions."""
    if not is_query_result(artifact):
        return None
    return {**artifact, "rows": artifact["rows"][:KEPT_ROWS], "row_count": len(artifact["rows"])}


def describe_tool_calls(messages: Sequence[AnyMessage]) -> str:
    """List every tool call with its result, for the checker."""
    calls: dict[str, str] = {}
    lines = []
    for message in messages:
        if isinstance(message, AIMessage):
            for call in message.tool_calls:
                arguments = json.dumps(call["args"], ensure_ascii=False)
                calls[call["id"]] = f"{call['name']} {arguments}"
        elif isinstance(message, ToolMessage) and message.tool_call_id in calls:
            label = "error" if message.status == "error" else "result"
            lines.append(f"{calls[message.tool_call_id]}\n{label}: {message.content}")
    return "\n\n".join(lines) or "None."
