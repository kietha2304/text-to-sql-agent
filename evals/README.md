# evals

Checks that the agent answers correctly and safely.

- `domains/`: questions, expected answers and paraphrases for each domain
- `routing/`: checks that the agent picks the right domain. Empty for now: `domains/` scores it on the way
- `isolation/`: checks that account A never sees account B's data. Empty for now
- `runner/`: code that runs the evals

## Run them

The agent must be set up, with its data and Langfuse running: see [Run it](../agent/README.md#run-it). From the
repository root:

```bash
uv run --project agent python evals/runner/run.py --suite domains 2>/dev/null
```

It asks the real agent each question, two at a time. The 10 questions take about a minute and cost about $0.40. It
lists what was wrong, and ends with exit code 1 if any reply was. A question that got no reply, for example because
OpenAI did not answer, is listed as `FAILED` and not scored. Leave out `2>/dev/null` to see the queries too.

| Option | Does |
| --- | --- |
| `--only finance` | Asks only the questions with this in their id |
| `--paraphrases` | Asks the paraphrases as well |
| `--name "shorter prompt"` | Names the run in Langfuse. The default is the time |

Every run is kept in [Langfuse](http://localhost:3000) under **Experiments**. Select two runs to compare them, for example
before and after a change to a prompt or to `knowledge/`. Each question links to its trace, which shows where the agent
went wrong. Runs have the environment `sdk-experiment`, so you can tell them apart from real chats.

## What is scored

| Score | Means |
| --- | --- |
| `correct` | The reply is an answer with every expected number in it. For something that is not in the data: the reply says so |
| `numbers` | The share of the expected numbers that are in the reply |
| `domain` | The agent picked the domain the question belongs to. The answer can still be correct without it |

Plain code compares the numbers, no model does. A number counts if it is in the text, a chart or a table, next to the
names it belongs to, such as the market. It may be rounded to two digits or more. The code does not see whether the rest
of the reply is true, so read a few replies as well.

**The agent does not see the example that holds the answer.** Most questions come from an example in `knowledge/`. For
that question, the example and its link are left out, so the agent has to work the answer out itself.

The model does not reply the same way each time. Run a question again before you trust a small difference.

## Add a question

Add it to the file of its domain in `domains/`:

```yaml
- id: orders_waiting_to_ship
  question: How many orders are waiting to be shipped right now?
  paraphrases:
    - How big is the backlog of orders sellers still have to ship?
  example: orders_waiting_to_ship.sql     # left out if no example answers it
  expect:
    answer:
      - SELECT count(*) AS waiting FROM fct_orders WHERE order_status = 'to_ship'
```

- **The answer is SQL**, because the data changes every day. It is queried at the start of each run, through the same
  gateway as the agent's queries, and again if a number is missing in the reply: an answer about right now can move
  while the agent works. Every number it returns must be in the reply, so select only what was asked for.
- **Check it by hand** against a verified example or a report before you add it.
- **Ask a question with one right answer:** say the period, and the unit if there could be several.
- **For something that is not in the data**, use `behavior: explains_not_available` instead of `answer`.

The scoring has tests of its own, which cost nothing:

```bash
uv run --project agent python -m pytest evals
```
