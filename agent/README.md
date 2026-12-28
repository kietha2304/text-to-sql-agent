# agent

Takes a question, finds the right part of `knowledge/`, gets the data through the gateway's MCP
tools, and checks its own draft before replying. It holds no data credentials: all data access goes
through `gateway/`.

## How a request flows

```mermaid
flowchart TD
    request([Request]) --> route["Pick the domain from<br/>the index in AGENT.md"]
    route -- "shared files and<br/>domain INDEX.md" --> think

    think["Reason over<br/>the results so far"] --> more{"Is more data<br/>worth a round?"}
    more == "yes, up to<br/>8 rounds" ==> run[["Run the calls,<br/>up to 8 at once"]]
    run == results ==> think

    run <-- "open_knowledge" --> files[(knowledge/)]
    run <-- MCP --> gateway[Gateway] <--> data[(Database)]

    more -- "no, or no<br/>rounds left" --> check{"Check<br/>the draft"}
    check == "rejected, up to<br/>5 attempts" ==> think
    check -- correct --> answer([Answer])
    check -- "cannot be answered,<br/>or 5 failed attempts" --> none([No answer, and why])
    check -- "request is<br/>ambiguous" --> clarify([Clarifying question])
    clarify -. "the user's reply<br/>starts a new run" .-> request
```

Thick arrows are the two loops: the inner one explores the data (`query_data`), the outer one retries a
rejected draft. Both have a limit, so neither can run forever.

| Step | What it does |
| --- | --- |
| `pick_domain` | A short Claude call reads the index in `AGENT.md` and picks the domains |
| `query_data` | Claude opens knowledge files and calls the MCP tools in rounds, reading the results after each, until it has a draft |
| `check_answer` | A separate Claude call compares the draft with the tool results and the knowledge |
| `respond` | Returns the draft, or says no trusted answer was found |

A rejected draft goes back to `query_data` with the reason. After 5 rejected attempts the user is
told there is no trusted answer, and is not shown the rejected draft.

## How it finds knowledge and picks a tool

Each file points to the next one, and what Claude reads decides which MCP tool it calls. This is the
path for a question about sales:

```mermaid
flowchart TD
    question([Question]) --> guide["AGENT.md<br/>index of domains"]
    guide -- "router picks the domain" --> index["domains/commercial/INDEX.md<br/>with glossary.md and conventions.md"]
    index --> plan{"What to look<br/>up this round?"}

    plan -- "a metric fits" --> metrics["generated/metrics/commercial.md<br/>what the metric means"]
    plan -- "only a table fits" --> notes["tables/fct_orders.md: traps<br/>generated/fct_orders.md: columns"]
    plan -- "not covered" --> missing["Say what is missing"]

    metrics --> query[["list_metrics, query_metrics<br/>several at the same time"]]
    notes --> sql[["describe_table, run_sql<br/>several at the same time"]]

    query --> read["Read the results together:<br/>what do they show?"]
    sql --> read
    read --> more{"Would more data make<br/>the answer more useful?"}
    more == "yes: next round, 8 at most" ==> plan
    more -- "no, or no rounds left" --> draft([Draft, then the check])
    missing --> draft

    classDef file fill:#fff4d6,stroke:#b7860b,color:#222
    classDef tool fill:#dcebff,stroke:#2f6fbf,color:#222
    class guide,index,metrics,notes file
    class query,sql tool
```

Yellow is a knowledge file. Blue is a set of MCP tools in the gateway.

Two examples:

| | What was GMV last month? | Which categories are low on stock? |
| --- | --- | --- |
| `AGENT.md` | GMV is in `commercial` | Stock is in `logistics` |
| `INDEX.md` | The `gmv` metric fits | No metric covers stock, but a table and an example do |
| Opened next | `metrics/commercial.md`: confirmed orders that were not cancelled | Notes on `fct_inventory_levels`: it includes stock that cannot be bought |
| Tool call | `query_metrics` with `gmv` by `metric_time__month` | `run_sql` on active variants, by category |
| Possible next round | Two queries at once: GMV by market, and buyers, orders and AOV against the month before | What will run out first, at the sales of the last 30 days |

Claude is told to follow this path, but code does not force it. The check step is told to reject a
`run_sql` answer if the table's notes were never opened.

### Rounds and limits

In each round Claude sends every call that does not depend on another's result, and they run at the
same time. It then reads the results and decides whether to look further, for example at what makes up
the number or why it looks unusual.

| Limit | Value | When it is reached |
| --- | --- | --- |
| Rounds in one attempt | 8 | Claude must reply with what it has, and say what it could not check |
| Calls at the same time | 8 | The others wait for a free slot |
| Attempts | 5 | The user is told there is no trusted answer, and why |
| Time and rows for one query | 30 seconds, 1000 rows | Set in `gateway/.env` |

So one request can never use more than 40 rounds. Opening knowledge files counts as a round too.

### When each file is loaded

| Files | Loaded |
| --- | --- |
| `AGENT.md` | Always. It is all the router sees |
| `glossary.md`, `conventions.md` | Always, once the domain is picked |
| `domains/<domain>/INDEX.md` | Only for the domains picked |
| Metric definitions, table notes and cards, examples | Only when Claude opens them with `open_knowledge` |

If no domain fits, the agent still replies, using the shared files. If the wrong one was picked, Claude
can open the right `INDEX.md` itself.

To add a domain, create `knowledge/domains/<name>/INDEX.md` and add it to the index in `AGENT.md`. A
test fails if a domain is missing from that index. No code change is needed.

## Where the code is

| Part | Job |
| --- | --- |
| `loop/graph.py` | The steps, the retry loop, and the model and limits |
| `loop/prompts.py` | What Claude is told when it routes, queries and checks |
| `loop/knowledge.py` | Loads a domain, and opens single files for Claude |
| `loop/gateway.py` | Starts the gateway and connects to it over MCP |
| `review/`, `integrations/` | Empty for now: high-stakes review, Slack and web |

## Run it

Needs [uv](https://docs.astral.sh/uv/). Run everything from the repository root.

1. Give the agent access to Claude:

   ```bash
   ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
   ```

2. Set up the gateway with steps 1 to 3 in [gateway/README.md](../gateway/README.md#run-it). The agent
   starts the gateway itself.
3. Ask a question:

   ```bash
   uv run --project agent python -m agent "What was GMV last month, and what drove the change?"
   ```

The reply goes to stdout. Progress goes to stderr: the domain picked, and each attempt, round,
tool call and check result.

The question, the knowledge files used and the query results are sent to the Claude API.

## Test it

The tests need a throwaway StarRocks. Wait about 30 seconds after the first command for it to start.

```bash
docker run -d --name agent-sample -p 127.0.0.1:19030:9030 starrocks/allin1-ubuntu:4.1.8
STARROCKS_TEST_PORT=19030 uv run --project agent python -m pytest agent/tests
```

They run the real gateway on five sample subscriptions, with Claude's replies scripted. They check the
flow, not how good Claude's answers are. That is the job of `evals/`. The sample data is not what `knowledge/`
describes, so do not use it to try real questions.

Do not run them at the same time as the gateway tests on one StarRocks: those fail when anything else changes the server.

## Change it

- **Limits, model, effort:** the constants at the top of `loop/graph.py`.
- **How far Claude explores:** step 7 in `knowledge/AGENT.md`, and `ANALYST` in `loop/prompts.py`.
- **What counts as a correct answer:** `CHECKER` in `loop/prompts.py`.
- **Metrics and column descriptions:** `data/`, then `scripts/sync_knowledge.sh`.
- **Traps, examples and business terms:** `knowledge/`. No code change is needed.

## Not done yet

- **No memory.** Each request stands alone. After a clarifying question, the terminal command starts a
  new run that includes the question and the user's reply.
- **Routing is not measured.** `evals/routing/` is empty. The graph returns the picked `domains`, so
  an eval can compare them with the expected ones.
