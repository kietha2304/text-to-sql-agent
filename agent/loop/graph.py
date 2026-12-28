"""The agent's workflow.

pick_domain -> query_data -> check_answer -> respond
                   ^               |
                   +---- retry ----+   at most MAX_ATTEMPTS attempts

Inside query_data, Claude works in rounds: it sends queries, reads the results, and decides whether to
look further. It gets at most MAX_ROUNDS rounds, and a round's queries run at the same time.

Each request stands alone: nothing is kept after the reply.
"""

import asyncio
import datetime
import json
import logging
from typing import Any, Literal, TypedDict

from anthropic import AsyncAnthropic
from anthropic.lib.tools import BetaAsyncFunctionTool, ToolError
from anthropic.types.beta import (
    BetaMessage,
    BetaMessageParam,
    BetaToolResultBlockParam,
    BetaToolUseBlock,
)
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel, ValidationError, create_model

from agent.errors import AgentError
from agent.loop.knowledge import GUIDE, list_domains, load_domains, load_files, open_knowledge
from agent.loop.prompts import ANALYST, CHECKER, OUT_OF_ROUNDS, ROUTER, with_knowledge

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
MAX_ROUNDS = 8  # rounds of tool calls in one attempt; after that Claude must reply
MAX_PARALLEL = 8  # tool calls running at the same time, to protect the database

MODEL_SETTINGS: dict[str, Any] = {
    "model": "claude-opus-5-6",
    "max_tokens": 16000,
    "output_config": {"effort": "medium"},
    "cache_control": {"type": "ephemeral"},
    # If a safety filter declines a request by mistake, another model answers it.
    "fallbacks": "default",
    "betas": ["server-side-fallback-2026-07-01"],
}


class Check(BaseModel):
    verdict: Literal["answer", "clarify", "no_answer", "retry"]
    reason: str


class Reply(BaseModel):
    status: Literal["answer", "clarify", "no_answer"]
    text: str


class State(TypedDict, total=False):
    question: str
    domains: list[str]  # picked from the index in AGENT.md
    knowledge: str  # the files every later step starts with
    messages: list[BetaMessageParam]  # the query_data conversation, across attempts
    attempts: int
    draft: str
    check: Check
    reply: Reply


def build_graph(claude: AsyncAnthropic, tools: list[BetaAsyncFunctionTool]) -> CompiledStateGraph:
    all_tools = {tool.name: tool for tool in [open_knowledge, *tools]}
    free_slot = asyncio.Semaphore(MAX_PARALLEL)

    async def pick_domain(state: State) -> State:
        """Route the request with the index in AGENT.md, then load only what it points to."""
        today = datetime.datetime.now(datetime.UTC).date()
        request = f"Today is {today:%A} {today} (UTC).\n\n{state['question']}"
        route = create_model("Route", domains=(list[Literal[*list_domains()]], ...))
        domains = (await decide(route, ROUTER, load_files([GUIDE]), request, effort="low")).domains
        log.info("Domains: %s", ", ".join(domains) or "none fits")
        return {
            "domains": domains,
            "knowledge": load_domains(domains),
            "messages": [{"role": "user", "content": request}],
            "attempts": 0,
        }

    async def query_data(state: State) -> State:
        """Let Claude query, read the results and query again, until it has a draft reply."""
        attempt = state["attempts"] + 1
        log.info("Attempt %d of %d", attempt, MAX_ATTEMPTS)
        messages = list(state["messages"])
        for round_number in range(1, MAX_ROUNDS + 2):
            out_of_rounds = round_number > MAX_ROUNDS
            if out_of_rounds:
                messages.append({"role": "user", "content": OUT_OF_ROUNDS})
            message = await claude.beta.messages.create(
                **MODEL_SETTINGS,
                system=with_knowledge(ANALYST.format(max_rounds=MAX_ROUNDS), state["knowledge"]),
                messages=messages,
                tools=list(all_tools.values()),
                tool_choice={"type": "none" if out_of_rounds else "auto"},
            )
            messages.append(message.to_param())
            if message.stop_reason != "tool_use":
                break
            calls = [block for block in message.content if block.type == "tool_use"]
            log.info("  round %d of %d", round_number, MAX_ROUNDS)
            results = await asyncio.gather(*(run_tool(call) for call in calls))
            messages.append({"role": "user", "content": results})
        return {"attempts": attempt, "messages": messages, "draft": finished_text(message)}

    async def run_tool(call: BetaToolUseBlock) -> BetaToolResultBlockParam:
        """Run one call. Claude gets errors it can fix; a gateway that has stopped ends the run."""
        result: BetaToolResultBlockParam = {"type": "tool_result", "tool_use_id": call.id}
        async with free_slot:
            log.info("    %s %s", call.name, json.dumps(call.input))
            try:
                if call.name not in all_tools:
                    raise ToolError(f"There is no tool {call.name!r}.")
                return {**result, "content": await all_tools[call.name].call(call.input)}
            except ToolError as error:
                return {**result, "content": error.content, "is_error": True}
            except ValueError as error:  # the input does not fit the tool
                return {**result, "content": str(error), "is_error": True}

    async def check_answer(state: State) -> State:
        """Judge the draft with a separate call that sees only the evidence, not the reasoning."""
        check = await judge(state)
        log.info("  check: %s. %s", check.verdict, check.reason)
        if check.verdict != "retry":
            return {"check": check}
        feedback: BetaMessageParam = {
            "role": "user",
            "content": f"A reviewer rejected that draft: {check.reason}\n\n"
            "Fix this, querying again if needed, then write the full reply to the original request.",
        }
        return {"check": check, "messages": [*state["messages"], feedback]}

    async def judge(state: State) -> Check:
        evidence = (
            f"<request>\n{state['messages'][0]['content']}\n</request>\n\n"
            f"<tool_calls>\n{describe_tool_calls(state['messages'])}\n</tool_calls>\n\n"
            f"<draft>\n{state['draft']}\n</draft>"
        )
        return await decide(Check, CHECKER, state["knowledge"], evidence)

    async def decide[Output: BaseModel](
        output: type[Output],
        instructions: str,
        knowledge: str,
        content: str,
        effort: str = "medium",
    ) -> Output:
        """Ask Claude for one decision in a fixed format, without tools."""
        try:
            message = await claude.beta.messages.parse(
                **{**MODEL_SETTINGS, "output_config": {"effort": effort}},
                system=with_knowledge(instructions, knowledge),
                messages=[{"role": "user", "content": content}],
                output_format=output,
            )
        except ValidationError as error:  # the reply was cut off in the middle of its JSON
            raise AgentError("Claude stopped before finishing a decision.") from error
        finished_text(message)
        return message.parsed_output

    graph = StateGraph(State)
    graph.add_node(pick_domain)
    graph.add_node(query_data)
    graph.add_node(check_answer)
    graph.add_node(respond)
    graph.add_edge(START, "pick_domain")
    graph.add_edge("pick_domain", "query_data")
    graph.add_edge("query_data", "check_answer")
    graph.add_conditional_edges("check_answer", retry_or_respond)
    graph.add_edge("respond", END)
    return graph.compile()


def retry_or_respond(state: State) -> Literal["query_data", "respond"]:
    if state["check"].verdict == "retry" and state["attempts"] < MAX_ATTEMPTS:
        return "query_data"
    return "respond"


def respond(state: State) -> State:
    check = state["check"]
    if check.verdict == "retry":
        # Out of attempts. Do not show the draft: it failed its check.
        text = (
            f"I could not get an answer I trust after {MAX_ATTEMPTS} attempts. "
            f"The last check found this problem: {check.reason}"
        )
        return {"reply": Reply(status="no_answer", text=text)}
    return {"reply": Reply(status=check.verdict, text=state["draft"])}


def finished_text(message: BetaMessage) -> str:
    """Return the message's text, or raise if Claude was cut off."""
    if message.stop_reason != "end_turn":
        raise AgentError(f"Claude stopped before finishing: {message.stop_reason}.")
    return "\n\n".join(block.text for block in message.content if block.type == "text").strip()


def describe_tool_calls(messages: list[BetaMessageParam]) -> str:
    """List every tool call with its result, for the checker."""
    calls: dict[str, str] = {}
    lines = []
    for message in messages:
        if isinstance(message["content"], str):
            continue
        for block in message["content"]:
            if message["role"] == "assistant" and block.type == "tool_use":
                calls[block.id] = f"{block.name} {json.dumps(block.input)}"
            elif message["role"] == "user" and block["type"] == "tool_result":
                content = block["content"]
                if not isinstance(content, str):
                    content = "\n".join(part.get("text", "") for part in content)
                label = "error" if block.get("is_error") else "result"
                lines.append(f"{calls[block['tool_use_id']]}\n{label}: {content}")
    return "\n\n".join(lines) or "None."
