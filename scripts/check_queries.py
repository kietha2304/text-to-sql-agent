"""Run every example in knowledge/ and every metric through the gateway, against the real data.

    uv run --project gateway --env-file gateway/.env python scripts/check_queries.py

Fails if one gives an error or nothing back. It cannot tell whether a number is right.
"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from gateway.config import Settings  # noqa: E402
from gateway.pipeline import Gateway  # noqa: E402

AT_A_TIME = 2  # more can run a small StarRocks out of memory


def main():
    gateway = Gateway.from_settings(Settings.from_env())

    def problem(path):
        try:
            result = gateway.run(path.read_text())
        except Exception as error:
            return f"{path.relative_to(ROOT)}: {error}"
        return None if result.rows else f"{path.relative_to(ROOT)}: no rows"

    failed = 0
    knowledge = ROOT / "knowledge"
    for kind, pattern in {
        "examples": "domains/*/examples/*.sql",
        "metrics": "generated/metrics/*/*.sql",
    }.items():
        start = time.monotonic()
        paths = sorted(knowledge.glob(pattern))
        with ThreadPoolExecutor(AT_A_TIME) as pool:
            problems = [text for text in pool.map(problem, paths) if text]
        failed += len(problems)
        seconds = time.monotonic() - start
        print(f"Ran {len(paths)} {kind} in {seconds:.0f}s, {len(problems)} failed.")
        for text in problems:
            print(f"  {text}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
