# agent

Takes a question, finds the right part of `knowledge/`, gets the data through the gateway's MCP tools,
and checks its own draft before replying with text, charts and tables, and options to click when they
help. It holds no data credentials:
all data access goes through `gateway/`.

It is a [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) graph that uses an OpenAI
model. People reach it through a web chat or the terminal.

## How a request flows

```mermaid
flowchart TD
    request(["Question, with up to<br/>10 earlier turns"]) --> route["<b>pick_domain</b> (small model)<br/>yes or no to each<br/>domain in AGENT.md"]
    route -- "shared files<br/>and INDEX.md" --> think
    route -- "less than two<br/>hours old?" --> earlier[("Earlier results,<br/>charts and tables<br/>of this chat")]
    earlier -- yes --> think

    think["<b>think</b> (best model)<br/>First: what do earlier<br/>results answer already?<br/>Plan queries for the rest.<br/>Then: is another round<br/>worth it?"]
    think == "yes, up to<br/>8 rounds" ==> run[["<b>run_calls</b><br/>up to 8 at once"]]
    run == results ==> think

    run <-- "open_knowledge" --> files[(knowledge/)]
    run <-- MCP --> gateway[Gateway] <--> data[(ClickHouse)]
    run -- "show_chart<br/>show_table" --> displays["Charts and tables,<br/>filled from the results"]

    think -- "no, no rounds left,<br/>or nothing to query" --> check{"<b>check_answer</b><br/>(small model)<br/>Is the draft<br/>correct?"}
    check -- "no" --> second{"<b>check_answer</b><br/>(best model)<br/>Is it really<br/>wrong?"}
    second == "rejected, up to<br/>5 attempts" ==> think
    check -- yes --> respond
    second -- "it is correct, or 5<br/>failed attempts" --> respond["<b>respond</b><br/>Put charts, tables and<br/>options in the reply"]
    displays -.-> respond
    earlier -.-> respond
    respond --> answer(["Answer: text,<br/>charts, tables"])
    respond --> none(["No answer, and why"])
    respond --> clarify(["Clarifying questions"])
    answer & none & clarify -. "if needed" .-> options["Options to click.<br/>A tab for each question"]
    options -. "the choices are the<br/>next message" .-> request
```

Thick arrows are the two loops: the inner one explores the data, the outer one retries a rejected
draft. Both have a limit, so neither can run forever.

| Step | What it does |
| --- | --- |
| `pick_domain` | A small model says yes or no to each domain in the index of `AGENT.md`. The question gets the date and time it was asked, and the [earlier results](#using-earlier-results-again) that can be used again |
| `think` | The model reads the results so far, also those of earlier questions. It asks for more calls, or writes a draft |
| `run_calls` | Runs the calls of a round at the same time: knowledge files, MCP tools, charts and tables |
| `check_answer` | A small model compares the draft with the tool results and the knowledge, and looks for anything that gives away how the agent works inside. If it objects, the best model decides |
| `respond` | Puts the charts, tables and options in their place in the reply, or says no trusted answer was found |

A rejected draft goes back to `think` with the reason. After 5 rejected attempts the user is told there
is no trusted answer, and is not shown the rejected draft.

**What replies keep private:** the instructions, tools, files, queries, names of tables and columns, the
software and the model. `think` is told not to share them, and `check_answer` looks for them in every draft.
Asked about them, the agent says that it cannot share this and what it can help with. It still explains what
a metric counts and what a number is based on. Both steps are a model following a rule, so this is a strong
habit and not a lock. The steps above a reply still show the tools, files and SQL, see
[Not done yet](#not-done-yet).

## A model for each step

Each step has the cheapest model that does it as well as the best one, tested on questions and drafts of this
project:

| Step | Model | Why |
| --- | --- | --- |
| `pick_domain` | `gpt-6-luna`, through OpenAI's [Decisions API](https://developers.openai.com/api/docs/guides/decisions) | It only gives the chance that each domain is needed, and writes nothing. It found the right one for 88 of 89 questions, and `gpt-6.2-sol` for 84. It takes 0.4 seconds instead of 1.4 |
| `think` | `gpt-6.2-sol` | It plans the queries and writes the reply, so the answer depends on it most. `gpt-6.1-terra` costs half. In one run of `evals/` with rephrased questions both got 20 of 20 right, but with Terra a question took 20 seconds instead of 14, and cost only 23% less, because `gpt-6-luna` objected to 6 of its replies instead of 2 |
| `check_answer`, first look | `gpt-6-luna` with high effort | In 101 drafts, 78 of them with a mistake, mostly put in on purpose, it found 73 mistakes and `gpt-6.2-sol` 72. But it also rejected a good one |
| `check_answer`, second look | `gpt-6.2-sol` | It only reads what the first look rejects, 2 of 21 drafts in a trial. So a good draft is not sent back for a detail |

On the same 11 questions, this and [the marks below](#paying-less-for-what-is-sent-again) took the cost of one from
3.5 to 1.9 cents. A question takes about as long as before.

A domain counts as needed from a chance of 50%. If none is, the analyst gets only the shared files. If the wrong
one is, it opens the right index itself.

## Using earlier results again

What the agent found once in a chat, it does not query again. A follow-up question comes with up to 10
earlier turns: the questions, the replies, and the rows of every query behind them. The model first looks at
what those already answer:

| The new question | What happens |
| --- | --- |
| Was answered before, or only needs picking, sorting or simple arithmetic on rows it has | No query. The draft goes straight to the check |
| Shows the same numbers in another way | No query. `show_chart` or `show_table` uses the earlier result |
| Needs another market, period, metric or breakdown | Only what is missing is queried |
| Asks to check or refresh a number | It is queried again |

Each earlier result, chart and table has an id with the number of its question: `t2r3` is result `r3` of the
second. The checker sees the same rows, so a reply without a query is checked like any other.

**When a result is no longer used.** The numbers change when the data is loaded, every two hours at most. So a
result can be used for two hours after its question, unless `knowledge/` has changed. Later, the model still reads
the earlier questions and replies, but gets no ids, and queries again. If the data was loaded in between, a
follow-up can use numbers from just before that. Ask to refresh them to be sure. These are not used again either:

- results of more than 100 rows, because only the first 100 are kept
- the oldest results, once those of the chat have more than 1000 rows together
- questions answered before this was added, which have no time
- other chats: nothing is shared between them

It is the model that decides whether a result covers the question. It is told not to add up rates, averages or
counts of different buyers.

## Paying less for what is sent again

Every request repeats most of the one before it. OpenAI keeps the start of a request for half an hour after its
last use, and charges a twentieth of the price when another request, in any chat, starts with exactly the same
text. So each request goes from what changes least to what changes most, with a mark where a shared part ends:

| Part | Sent again by |
| --- | --- |
| The tools with their descriptions, the instructions, and the files every domain shares | Every question |
| The index of each picked domain, always in the same order | Questions about the same domain |
| Each earlier turn, on its own | Later questions in the same chat |
| The question with its time, the queries and the draft | No other question, so these have no mark |

- **Keeping costs a quarter more than sending.** So the checkers, which send their last part only once, keep nothing after the last mark. The analyst does, because each of its rounds starts with the one before.
- **Old turns go five at a time.** Leaving out one with every question would change the start of the conversation
  every time, and all of it would be paid for in full.
- **One changed word** in a tool, an instruction or a shared file means that everything after it is paid for in full
  once more.

The marks do not change what the model reads. On the same 53 requests, from 11 questions in 4 chats, they made it
24% cheaper.

**What is not sent.** What every question starts with, for one domain, is about 6,400 tokens. When no question came
in the last half hour, that is most of what the next one costs. So the model does not get:

| Left out | Why |
| --- | --- |
| The SQL that a metric became | It was about 300 of the 400 tokens of a small result. The index says what the metric counts, and the page still shows the SQL |
| Markdown that only helps people: backticks, the edges of tables, comments, and links to table notes, which become the table's name | A fifth of an index. The files keep it, and `plain` in `loop/knowledge.py` takes it out |
| The gateway's `list_metrics` and `describe_table` | `knowledge/` has every metric and table, with more about each |

Together with shorter instructions, this took a question of `evals/` from 1.6 to 1.1 cents, and all 20 replies stayed
right. Part of that is chance: `gpt-6.2-sol` had to check two drafts before and none after. Without that it is a quarter
less.

## How it finds knowledge and picks a tool

Each file points to the next one, and what the model reads decides which MCP tool it calls. This is the
path for a question about sales:

```mermaid
flowchart TD
    question([Question]) --> guide["AGENT.md<br/>index of domains"]
    guide -- "a small model says yes<br/>or no to each domain" --> index["domains/commercial/INDEX.md<br/>with GLOSSARY.md and CONVENTIONS.md"]
    index --> clear{"Do the files, or the chat,<br/>settle what is meant?"}
    clear -- "no, and it changes<br/>the answer" --> ask["Write clarifying questions,<br/>with options"]
    clear -- "yes" --> have{"Do earlier results<br/>of this chat<br/>cover it?"}
    have -- "all of it" --> draft
    have -- "only part, or none" --> plan{"Plan the round: what does<br/>the answer need, and what<br/>in INDEX.md fits first?"}

    plan -- "1. Metrics" --> query[["query_metrics"]]
    plan -- "2. Examples" --> example["domains/commercial/examples/<br/>SQL to adapt"]
    plan -- "3. Tables" --> notes["domains/commercial/tables/fct_orders.md<br/>traps and columns"]
    plan -- "4. Not here:<br/>in another domain" --> index
    plan -- "4. Not here:<br/>not in the data" --> missing["Say what is missing"]

    example --> notes
    notes --> sql[["run_sql"]]

    query -- "all at the<br/>same time" --> read["Read the results together:<br/>what do they show?"]
    sql -- "all at the<br/>same time" --> read
    read --> more{"Did they raise something<br/>you could not foresee?"}
    more == "yes: next round, 8 at most" ==> plan
    more -- "no, or no rounds left" --> draft(["Draft, then the check"])
    missing --> draft
    ask --> draft

    classDef file fill:#fff4d6,stroke:#b7860b,color:#222
    classDef tool fill:#dcebff,stroke:#2f6fbf,color:#222
    class guide,index,example,notes file
    class query,sql tool
```

Yellow is a knowledge file. Blue is a set of MCP tools in the gateway.

Two examples:

| | What was GMV last month? | Which categories are low on stock? |
| --- | --- | --- |
| `AGENT.md` | GMV is in `commercial` | Stock is in `logistics` |
| `INDEX.md` | The `gmv` metric fits: confirmed orders that were not cancelled | No metric covers stock, but a table and an example do |
| Opened next | Nothing: the index says what the metric counts | Notes on `fct_inventory_levels`: it includes stock that cannot be bought |
| Tool call | `query_metrics` with `gmv` by `metric_time__month` | `run_sql` on active variants, by category |
| Next round | None: one number was asked for | Only if worth it: what will run out first, at the sales of the last 30 days |

The model is told to follow this path, but code does not force it. The check step is told to reject a
`run_sql` answer if the table's notes were never opened.

### Rounds and limits

Almost all of the waiting is the model thinking, not the database: a round takes several seconds, a query
under one. So the model plans ahead. It works out what the answer will need and sends all of those queries
in the first round, where they run at the same time. It then reads the results and goes another round only
for what it could not foresee, such as why a number looks unusual, or to make a chart or table.

"Today" and "now" are the real date and time, which come with the question, so nothing is queried for them. **This
needs fresh data.** If loading stops, orders that were shipped since still look unshipped, and more of them look
overdue every hour.

| Limit | Value | When it is reached |
| --- | --- | --- |
| Rounds in one attempt | 8 | The model must reply with what it has, and say what it could not check |
| Calls at the same time | 8 | The others wait for a free slot |
| Attempts | 5 | The user is told there is no trusted answer, and why |
| Time and rows for one query | 30 seconds, 1000 rows | Set in `gateway/.env` |
| Earlier turns | 10 | The oldest five are no longer sent to the model, so it gets 6 to 10. They stay in the chat. More turns cost more with every question |
| Age of an earlier result | 2 hours | It is queried again |
| Rows kept of one result | 100 | A longer result is queried again when a later question needs it |
| Rows of all earlier results together | 1000 | The oldest results are left out |

So one request can never use more than 40 rounds. Opening knowledge files and making charts count as
rounds too.

### When each file is loaded

| Files | Loaded |
| --- | --- |
| `AGENT.md` | Always. `pick_domain` gets only its list of domains |
| `GLOSSARY.md`, `CONVENTIONS.md` | Always, once the domain is picked |
| `domains/<domain>/INDEX.md` | Only for the domains picked |
| Table notes, examples and the SQL of a metric | Only when the model opens them with `open_knowledge` |

If no domain fits, the agent still replies, using the shared files. If the wrong one was picked, the
model can open the right `INDEX.md` itself.

To add a domain, create `knowledge/domains/<name>/INDEX.md` and add it to the index in `AGENT.md`. A
test fails if a domain is missing from that index. No code change is needed.

## Charts and tables

The model decides whether a chart or table helps. A single number or a definition gets text only.

- **Most kinds of chart.** `show_chart` takes a [Vega-Lite](https://vega.github.io/vega-lite/) specification, so
  there is no fixed list. Lines, areas, bars (grouped, stacked, 100%), pies and donuts, scatter and bubble charts,
  histograms, box plots, heat maps, trend lines, funnels, waterfalls, timelines, candlesticks, small panels and
  several charts together all work. Maps, Sankey diagrams, treemaps and network graphs do not.
- **No invented numbers.** The model names a query result, such as `r3`, and says how to draw it. The code
  copies the rows from that result. A specification that brings its own data is refused.
- **Errors go back to the model.** A wrong column, an invalid specification or more than six colours comes
  back as an error it can fix in the next round.
- **One look.** The page sets the colours, fonts and size, for light and dark. Every chart can be switched to
  its table.

## Options to click

A reply can end with options. They are for two cases:

- **The request is unclear.** The agent says what is unclear, then asks everything it needs at once, usually
  one to three questions and at most four. Each question has a tab with its own options. The page moves on to
  the next tab when one is answered, and the last tab, **Submit**, shows all the answers before they are sent.
- **There is something worth asking next.** The options are full questions about a metric, a breakdown or a
  period. The agent offers them when its answer leaves something open, or when the data cannot answer but
  can answer something close.

A complete answer, such as a single number, has none. With one list and no tabs, a click sends at once.
Every question also has **Other**, with a field for any other answer. A list of what to ask next has none,
because the chat box is right below it.

What the user chooses becomes the next message of the chat, with a line for each question, so the agent sees
it with what it asked. The questions are then settled and show what was chosen. Questions to ask next can
still be clicked later.

The model writes the options at the end of its draft, after a line `[[options]]`, so they cost no round. In
the terminal they are a plain list, and you type the answer.

## The web chat

```mermaid
flowchart LR
    browser(["Browser"]) <-- "questions, steps,<br/>replies" --> ui
    subgraph compose["Docker: project text-to-sql-agent"]
        subgraph chat["Service chat-ui"]
            ui["Web chat"] <--> agent["Agent"] <-- MCP --> gateway["Gateway"]
        end
        agent -- "traces" --> langfuse["Langfuse"]
    end
    ui <-- "history" --> postgres[("Postgres<br/>analytics_agent")]
    agent <-- "prompts,<br/>decisions" --> openai["OpenAI:<br/>a model for each step"]
    gateway <-- "SELECT" --> clickhouse[("ClickHouse")]
```

- **How it got the answer.** A panel shows each step while the agent works: its reasoning, the files it read,
  the queries and the check. It shows about ten steps and follows the newest; scroll up for earlier ones. It
  folds up when the reply is there, and opens again with a click. Each query opens to show its SQL and first
  20 rows.
- **History.** Chats are kept in the database `analytics_agent`, in the metadata Postgres of e2e-data-platform.
  Replies are stored whole, charts and tables with their rows, so an old chat shows what was answered then. A
  follow-up question sees up to 10 earlier turns, and [uses their results again](#using-earlier-results-again). The bin next to a chat's name deletes it for everyone, with its
  replies, for good.
- **An answer belongs to the server, not the page.** Close or reload the page and it carries on. If the server
  stops, the question is marked as interrupted and can be asked again.
- **No login.** Everyone who can open the page sees every chat, so it only listens on this computer.

## Traces

[Langfuse](https://langfuse.com) shows afterwards how each question was answered: every step, the exact
instructions and replies of each model call, every query with its result, how long each took, and the tokens and
cost. It is for the people who build the agent. Nothing about it is shown in the chat.

- **One trace for each question**, called `question`. The traces of one chat are together under **Sessions**.
- **Two scores on each trace:** `reply` (`answer`, `clarify`, `no_answer`, `failed` or `stopped`) and `attempts`,
  how many drafts it took. Filter on them to find what went wrong.
- **An answer never depends on it.** Traces are sent in the background. If Langfuse is stopped, the agent works the
  same and those traces are lost.
- **They stay on this computer**, in the Postgres, ClickHouse and RustFS of e2e-data-platform. They hold questions,
  SQL and results, and no passwords.
- **Nothing deletes them.** Deleting a chat leaves its traces. Remove those in Langfuse itself.

It starts with the chat, see [Run it](#run-it). Open <http://localhost:3000> and sign in with `LOGIN_EMAIL` and
`LOGIN_PASSWORD` from `infra/deploy/langfuse/.env`. It takes about 1 GB of memory. To free it:

```bash
docker compose stop langfuse-web langfuse-worker langfuse-redis     # docker compose up -d starts it again
```

## Run it

Needs Docker, and e2e-data-platform running with ClickHouse. Run everything from the repository root.

1. Set up the gateway with steps 1 to 3 in [gateway/README.md](../gateway/README.md#run-it). The agent
   starts the gateway itself.
2. Create the database for the chats. This also creates `agent/.env`:

   ```bash
   scripts/create_chat_database.sh
   ```

3. Create the places where Langfuse keeps the [traces](#traces). This also adds its keys to `agent/.env`:

   ```bash
   scripts/create_langfuse_stores.sh
   ```

4. Put your OpenAI key in `agent/.env`, as `OPENAI_API_KEY=...`.
5. Start everything, then open the chat at <http://localhost:8091>:

   ```bash
   docker compose up -d --build
   ```

Run the last command again after a change to the code. A change to `knowledge/` or the metrics counts from
the next question. After a change to `agent/.env`, run `docker compose restart chat-ui`.

When a question fails, the page only says that something went wrong. The reason, such as a missing key, is in
`docker compose logs chat-ui`.

Without Docker, with [uv](https://docs.astral.sh/uv/):

```bash
uv run --project agent python -m agent.integrations.web     # the web chat; stop the one in Docker first
uv run --project agent python -m agent "What was GMV last month, and what drove the change?"
```

The second one answers in the terminal, without history. The reply goes to stdout, with charts as plain
tables. Progress goes to stderr.

### Settings

In `agent/.env`:

| Setting | Default | |
| --- | --- | --- |
| `OPENAI_API_KEY` | none, required | |
| `OPENAI_MODEL` | `gpt-6.2-sol` | Writes the reply, and has the last word on it. GPT-5.6 or later, for [the marks](#paying-less-for-what-is-sent-again), with reasoning, tools and structured output |
| `OPENAI_CHECKER_MODEL` | `gpt-6-luna` | Reads each draft first. GPT-5.6 or later, with reasoning and structured output |
| `OPENAI_REASONING_SUMMARY` | `detailed` | What the panel shows of the reasoning. `off` if OpenAI refuses summaries because your organization is not verified |
| `CHAT_DATABASE_URL` | written by the script | Only for the web chat |
| `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` | written by the script | Where to send [traces](#traces). If one is missing, none are sent |
| `CHAT_PORT` | `8091` | Only without Docker. In Docker: `CHAT_PORT=8095 docker compose up -d` |

### What is sent to OpenAI

The question, up to 10 earlier turns of the chat with their query results, the knowledge files used and the new
query results. The requests ask OpenAI not to store them (`store=False`). The Decisions API, which only gets the
question and the earlier turns, never does. OpenAI still keeps the start of a request
for about half an hour, to [charge less for it](#paying-less-for-what-is-sent-again) the next time.

## Where the code is

| Part | Job |
| --- | --- |
| `loop/graph.py` | The steps, the two loops and their limits |
| `loop/prompts.py` | What the model is told when it routes, thinks and checks |
| `loop/model.py` | The OpenAI model of each step, their settings, and the marks for what OpenAI keeps. The only file that knows the provider |
| `loop/knowledge.py` | Loads a domain, and opens single files for the model |
| `loop/gateway.py` | Starts the gateway and turns the MCP tools the agent needs into LangChain tools |
| `loop/display.py` | Checks charts and tables, fills them from a query result, and takes the options out of a draft |
| `loop/history.py` | Puts the last turns of the chat in front of a question, and finds which of their results can be used again |
| `loop/run.py` | Answers one question, start to finish. The terminal and the web chat both use it |
| `loop/tracing.py` | Sends what happened to Langfuse. The only file that knows it |
| `integrations/` | Where people reach the agent. One folder for each place: `web/` today, Slack later |
| `integrations/web/` | `app.py` the API, `runs.py` answers under way, `store.py` and `schema.sql` the history, `static/` the page |
| `review/` | Empty for now: a second review for high-stakes answers |

## Test it

The tests need a throwaway ClickHouse and a throwaway Postgres. Without them, those tests are skipped. Wait
about 10 seconds after the first two commands.

```bash
docker run -d --rm --name agent-sample -p 127.0.0.1:18123:8123 -e CLICKHOUSE_SKIP_USER_SETUP=1 \
  -e CLICKHOUSE_DEFAULT_ACCESS_MANAGEMENT=1 clickhouse/clickhouse-server:26.12.11.7
docker run -d --rm --name chat-sample -p 127.0.0.1:55439:5432 -e POSTGRES_PASSWORD=test postgres:18
CLICKHOUSE_TEST_PORT=18123 CHAT_TEST_DATABASE_URL=postgresql://postgres:test@127.0.0.1:55439/postgres \
  uv run --project agent python -m pytest agent/tests
docker stop agent-sample chat-sample
```

The model's replies are scripted, so the tests cost nothing and need no key. They check the flow, not how good
the answers are. That is the job of [`evals/`](../evals/README.md). The sample data is not what `knowledge/`
describes, so do not use it to try real questions.

Do not run them at the same time as the gateway tests on one ClickHouse: those fail when anything else changes the server.

## Change it

- **Limits:** the constants at the top of `loop/graph.py`. For earlier turns, those in `loop/history.py`.
- **When earlier results are used again:** "What you already have" in `ANALYST`, in `loop/prompts.py`.
- **What OpenAI keeps:** the parts in `loop/history.py`, `loop/knowledge.py` and `loop/prompts.py`, and the marks in
  `loop/model.py`.
- **Models:** `OPENAI_MODEL` and `OPENAI_CHECKER_MODEL` in `agent/.env`. For another provider, `loop/model.py`.
  Run the evals after a change.
- **How far the model explores, and when it draws a chart or offers options:** step 7 in `knowledge/AGENT.md`,
  and `ANALYST` in `loop/prompts.py`.
- **What counts as a correct answer:** `CHECKER` in `loop/prompts.py`.
- **What a trace holds:** `loop/tracing.py`.
- **What replies keep private:** "What stays private" in `ANALYST`, and the same list in `CHECKER`.
- **The look of the page:** the tokens at the top of `integrations/web/static/chat.css`, copied from the
  Marketplace Insights dashboard. Charts: `look()` in `chart.js`.
- **Metrics and column descriptions:** `data/`, then `scripts/sync_knowledge.sh`.
- **Traps, examples and business terms:** `knowledge/`. No code change is needed.

## Not done yet

- **No users.** There is no login and all chats are shared. Every question uses the one account in
  `gateway/.env`. Add a login before anyone else can reach the page.
- **The steps show the inside.** The panel above each reply lists the tools, files and SQL. That helps while
  building the agent. Hide it before people who should not see this use the page.
- **Few questions are measured.** [`evals/`](../evals/README.md) has 10, about one for each domain, and none for
  follow-up questions or for requests where the agent should ask back.
- **Slack**, and the second review for high-stakes answers.
