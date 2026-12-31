"""Write what comes from the dbt project in data/ into knowledge/domains/, and check knowledge/.

In each domain it writes the metrics in INDEX.md, the SQL behind each one in metrics/, and the
columns in each table's notes. The rest of those files is written by hand.

    uv run --project gateway python scripts/build_table_cards.py    # write, after dbt build
    python scripts/build_table_cards.py --check                     # check, needs nothing else
"""

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE = ROOT / "knowledge"
DOMAINS = KNOWLEDGE / "domains"
MANIFEST = ROOT / "data/target/manifest.json"
TABLES = ["internal_mcp.*"]  # the same tables as GATEWAY_TABLES in gateway/.env
# What lies between two of these comments is written by this script.
METRICS = ("<!-- Metrics: written by scripts/build_table_cards.py -->", "<!-- End of metrics -->")
COLUMNS = ("<!-- Columns: written by scripts/build_table_cards.py -->", "<!-- End of columns -->")


def clean(text):
    return " ".join((text or "").split())


def cell(text):
    return clean(text).replace("|", "\\|")


def fill(text, marks, lines):
    """Replace what is between two comments, or return None if the text does not have them."""
    start, end = marks
    if start not in text or end not in text:
        return None
    return text.split(start)[0] + "\n".join([start, *lines, end]) + text.split(end)[1]


def accepted_values(manifest, model_id):
    """Map column name to allowed values, taken from accepted_values tests."""
    values = {}
    for node in manifest["nodes"].values():
        meta = node.get("test_metadata") or {}
        if meta.get("name") == "accepted_values" and node.get("attached_node") == model_id:
            values[node["column_name"]] = meta["kwargs"]["values"]
    return values


def render_columns(model, allowed):
    lines = [
        "## Columns",
        "",
        clean(model["description"]) or "No description.",
        "",
        "| Column | Description |",
        "| --- | --- |",
    ]
    for col in model["columns"].values():
        text = clean(col["description"])
        if col.get("data_type"):
            text = f"{col['data_type']}. {text}"
        if col["name"] in allowed:
            text += " Values: " + ", ".join(f"`{v}`" for v in allowed[col["name"]]) + "."
        lines.append(f"| `{col['name']}` | {cell(text)} |")
    return lines


def prefixes(metric):
    """Split shop__shop_type and the like into {"shop__": ["shop_type", ...]}."""
    found = defaultdict(list)
    for name in metric.dimensions:
        prefix, separator, column = name.rpartition("__")
        found[prefix + separator].append(column)
    return found


def group_names(metric):
    """The keys a metric has, then the prefixes that are no key: a key can always be a prefix too."""
    found = prefixes(metric)
    keys = found.pop("", [])
    return [*keys, *(f"{p}…" for p in sorted(found) if p.removesuffix("__") not in keys)]


def described_by(manifest):
    """Map an entity, such as shop, to the table that describes it."""
    tables = {}
    for model in manifest["semantic_models"].values():
        primary = [e["name"] for e in model["entities"] if e["type"] == "primary"]
        tables[(primary or [model["primary_entity"]])[0]] = model["refs"][0]["name"]
    return tables


def render_metrics(domain, metrics, entities, notes):
    """The metrics in a domain's INDEX.md, and what each can be grouped by.

    The index is part of every prompt about its domain, so keep this short.
    """
    names = {metric.name: group_names(metric) for metric in metrics}
    shared = [n for n in names[metrics[0].name] if all(n in other for other in names.values())]
    # What a metric has besides those. Metrics with the same names share a letter.
    more = {m: ", ".join(f"`{n}`" for n in found if n not in shared) for m, found in names.items()}
    groups = [group for group in dict.fromkeys(more.values()) if group]
    letters = {group: chr(ord("A") + number) for number, group in enumerate(groups)}

    lines = [
        "Use them by name with `query_metrics`. The SQL behind each one is in [`metrics/`](metrics/), "
        f"such as `metrics/{metrics[0].name}.sql`.",
        "",
        "| Metric | Meaning | By |",
        "| --- | --- | --- |",
    ]
    for metric in metrics:
        letter = letters.get(more[metric.name], "")
        lines.append(f"| `{metric.name}` | {cell(metric.description)} | {letter} |")
    lines += [
        "",
        "### Group by and filter on",
        "",
        f"Every metric here: {', '.join(f'`{n}`' for n in shared)}. The letter under By adds:",
        "",
        *(f"- **{letter}:** {group}" for group, letter in letters.items()),
        "",
        "Each one can be followed by a name from this table, as in `market__market_name`, and a date by a "
        "grain: `metric_time__month`. The links explain the names.",
        "",
        "| Prefix | Names |",
        "| --- | --- |",
    ]
    columns = {}
    for metric in metrics:
        columns |= prefixes(metric)
    columns.pop("", None)
    for prefix, found in sorted(columns.items()):
        entity = prefix.removesuffix("__").split("__")[-1]
        same = f"{entity}__"
        listed = ", ".join(f"`{name}`" for name in found)
        if same != prefix and columns.get(same) == found:
            listed = f"The same as `{same}…`"
        path = notes[entities[entity]].relative_to(DOMAINS / domain, walk_up=True).as_posix()
        lines.append(f"| [`{prefix}…`]({path}) | {listed} |")
    return lines


def write_all():
    # Imported here, so that --check runs without the gateway installed.
    sys.path.insert(0, str(ROOT))
    from gateway.catalog import Catalog

    if not MANIFEST.exists():
        sys.exit(f"{MANIFEST} is missing. Run dbt build first: see data/README.md.")
    catalog = Catalog.load(MANIFEST, None, TABLES)
    manifest = json.loads(MANIFEST.read_text())

    notes = {path.stem: path for path in DOMAINS.glob("*/tables/*.md")}
    problems = [
        f"{name}: has no notes. Write domains/<domain>/tables/{name}.md and list it in INDEX.md."
        for name in sorted(catalog.tables.keys() - notes.keys())
    ] + [
        f"{name}: has notes, but is not in data/. Delete them."
        for name in sorted(notes.keys() - catalog.tables.keys())
    ]
    if problems:
        sys.exit("Nothing written. knowledge/ needs work first:\n  " + "\n  ".join(problems))

    for model_id, model in manifest["nodes"].items():
        if model_id.startswith("model.") and model["name"] in catalog.tables:
            path = notes[model["name"]]
            text = path.read_text()
            if COLUMNS[0] not in text:  # new notes
                text = f"{text.rstrip()}\n\n" + "\n".join(COLUMNS) + "\n"
            path.write_text(
                fill(text, COLUMNS, render_columns(model, accepted_values(manifest, model_id)))
            )

    domains = {}
    # finance.yml holds the metrics of the domain finance, in the order to list them.
    for path in sorted({m["original_file_path"] for m in manifest["metrics"].values()}):
        text = (ROOT / "data" / path).read_text().split("\nmetrics:\n")[1]
        names = re.findall(r"^  - name: (\w+)$", text, re.MULTILINE)
        domains[Path(path).stem] = [catalog.metrics[n] for n in names if n in catalog.metrics]
    for old in DOMAINS.glob("*/metrics/*.sql"):
        old.unlink()
    entities = described_by(manifest)
    month = ["metric_time__month"]
    for domain, metrics in domains.items():
        index = DOMAINS / domain / "INDEX.md"
        rows = render_metrics(domain, metrics, entities, notes)
        text = fill(index.read_text() if index.exists() else "", METRICS, rows)
        if text is None:
            sys.exit(f"{index} needs these two lines, where its metrics go:\n" + "\n".join(METRICS))
        index.write_text(text)
        folder = DOMAINS / domain / "metrics"
        folder.mkdir(exist_ok=True)
        for metric in metrics:
            query = catalog.metric_layer.write_sql(
                [metric.name], month, [], month, None, "clickhouse"
            )
            (folder / f"{metric.name}.sql").write_text(
                f"-- {metric.label} by month. Generated by scripts/build_table_cards.py: do not edit.\n"
                f"{query.sql('clickhouse', pretty=True, comments=False)}\n"
            )
    print(f"Wrote the columns of {len(catalog.tables)} tables, and {len(catalog.metrics)} metrics.")


def find_problems():
    """Every table and metric needs an INDEX.md row, and nothing may point to a missing file."""
    notes = sorted(DOMAINS.glob("*/tables/*.md"))
    tables = [path.stem for path in notes]
    known = {*tables, *(path.stem for path in DOMAINS.glob("*/metrics/*.sql"))}
    listed = set()
    problems = []
    for index in sorted(DOMAINS.glob("*/INDEX.md")):
        # The name in the first cell of a table row, with or without a link.
        names = set(re.findall(r"^\|\s*\[?`(\w+)`", index.read_text(), re.MULTILINE))
        listed |= names
        for name in sorted(names - known):
            problems.append(f"{index.relative_to(KNOWLEDGE)}: {name} has no notes and is no metric")
        for example in sorted((index.parent / "examples").glob("*.sql")):
            if f"examples/{example.name}" not in index.read_text():
                problems.append(f"{index.relative_to(KNOWLEDGE)}: does not list {example.name}")
    for name in sorted(known - listed):
        problems.append(f"{name}: not in any domain INDEX.md")

    for name in sorted({name for name in tables if tables.count(name) > 1}):
        problems.append(f"{name}: has notes in more than one domain")
    for path in notes:
        if "\n## Columns\n" not in path.read_text():
            problems.append(f"{path.relative_to(KNOWLEDGE)}: has no columns, run sync_knowledge.sh")

    for file in sorted(KNOWLEDGE.rglob("*.md")):
        for link in re.findall(r"\]\(([^)#:]+)\)", file.read_text()):
            target = file.parent / link
            # A Mac finds index.md when the file is INDEX.md. The agent and Linux do not.
            if not target.exists() or target.name not in os.listdir(target.parent):
                problems.append(f"{file.relative_to(KNOWLEDGE)}: broken link {link}")
    return problems


def main():
    parser = argparse.ArgumentParser(description="Build and check the knowledge files.")
    parser.add_argument("--check", action="store_true", help="only check, write nothing")
    if not parser.parse_args().check:
        write_all()
    elif problems := find_problems():
        sys.exit("knowledge/ needs work:\n  " + "\n  ".join(problems))
    else:
        print("knowledge/ is complete.")


if __name__ == "__main__":
    main()
