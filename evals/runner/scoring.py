"""Compare a reply with the right answer. Plain code, so the same reply always gets the same score.

A number counts when the reply shows it, in its text or in a chart or table, next to the names it
belongs to. It may be rounded, to two digits or more: 0.8487 may be shown as 84.9% or 85%, and
1.4 million not as 1 million.
"""

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
from typing import Any

SCALE = {
    "%": 0.01, "percent": 0.01, "k": 1e3, "thousand": 1e3,
    "m": 1e6, "mn": 1e6, "million": 1e6, "bn": 1e9, "billion": 1e9,
}  # fmt: skip
MONTH = (
    r"\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?"
    r"|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
)
# 2026-11-30, November 2026, November 30, and November 1–30, 2026
DATE = re.compile(
    rf"\b\d{{4}}-\d{{2}}-\d{{2}}\b|{MONTH} \d{{4}}\b"
    rf"|{MONTH} \d{{1,2}}(?:\s?[–-]\s?\d{{1,2}})?(?![.,]?\d)(?:,? \d{{4}}\b)?",
    re.IGNORECASE,
)
NUMBER = re.compile(
    r"(?<![\w.])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"(?:\s?(%|(?:percent|k|thousand|mn?|million|bn|billion)\b))?",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Fact:
    """One number of the right answer, with the names in its row, such as a market or a month."""

    names: tuple[str, ...]
    column: str
    value: float
    before: float | None = None  # its value when the question was asked, if it was looked up twice

    def __str__(self) -> str:
        return f"{' '.join((*self.names, self.column))} = {self.value:,.4g}".replace("_", " ")


@dataclass(frozen=True)
class Shown:
    """One number of a reply, with the words around it."""

    value: float
    step: float  # what one more in its last digit is worth
    words: frozenset[str]

    def is_fact(self, fact: Fact) -> bool:
        if not words(" ".join(fact.names)) <= self.words:
            return False
        low, high = sorted((fact.value, fact.value if fact.before is None else fact.before))
        off, size = max(low - self.value, self.value - high, 0), abs(fact.value)
        if off <= 1e-6 * size:
            return True
        # A little over half a step: a number may be rounded by the query and again by the reply.
        return off <= 0.6 * self.step and self.step <= 0.1 * size


def facts(columns: list[str], rows: Iterable[list[Any]]) -> list[Fact]:
    """The right answer, from the result of its query. Every number in it has to be in the reply."""
    found = []
    for row in rows:
        numbers = {column: as_number(cell) for column, cell in zip(columns, row, strict=True)}
        names = tuple(str(cell) for cell in row if as_number(cell) is None)
        found += [
            Fact(names, column, float(number))
            for column, number in numbers.items()
            if number is not None
        ]
    return found


def moved(before: Iterable[Fact], after: Iterable[Fact]) -> list[Fact]:
    """The right answer of now, with what it was. A reply can show any number in between."""
    was = {(fact.names, fact.column): fact.value for fact in before}
    return [replace(fact, before=was.get((fact.names, fact.column))) for fact in after]


def missing(right: Iterable[Fact], blocks: Iterable[dict[str, Any]]) -> list[Fact]:
    shown = [number for block in blocks for number in numbers_in(block)]
    return [fact for fact in right if not any(number.is_fact(fact) for number in shown)]


def numbers_in(block: dict[str, Any]) -> list[Shown]:
    if block["type"] == "text":
        return [number for line in block["text"].splitlines() for number in numbers_in_line(line)]
    if block["type"] == "table":
        headings = {column["column"]: column["label"] for column in block["shown"]}
    elif block["type"] == "chart":
        spec = json.dumps(block["spec"])
        headings = {column: column for column in block["columns"] if json.dumps(column) in spec}
    else:  # options are not findings
        return []
    found = []
    for row in block["rows"]:
        cells = {
            name: cell for name, cell in zip(block["columns"], row, strict=True) if name in headings
        }
        names = [str(cell) for cell in cells.values() if as_number(cell) is None]
        for name, cell in cells.items():
            if (number := as_number(cell)) is None:
                continue
            around = words(" ".join([block["title"], headings[name], *names]))
            step = 10.0 ** min(int(number.as_tuple().exponent), 0)
            found.append(Shown(float(number), step, around))
            if "%" in headings[name] or around & {"percent", "percentage", "pct"}:
                found.append(Shown(float(number) / 100, step / 100, around))
    return found


def numbers_in_line(line: str) -> list[Shown]:
    line = DATE.sub(" ", line)
    found = []
    for digits, scale in NUMBER.findall(line):
        number = Decimal(digits.replace(",", ""))
        times = SCALE.get(scale.lower(), 1)
        step = 10.0 ** int(number.as_tuple().exponent)
        found.append(Shown(float(number) * times, step * times, words(line)))
    return found


def words(text: str) -> frozenset[str]:
    return frozenset(re.findall(r"[^\W_]+", text.lower()))


def as_number(cell: Any) -> Decimal | None:
    """The gateway sends exact decimals as text."""
    if cell is None or isinstance(cell, bool):
        return None
    try:
        number = Decimal(str(cell))
    except InvalidOperation:
        return None
    return number if number.is_finite() else None
