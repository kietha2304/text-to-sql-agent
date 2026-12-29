"""Create sample data on a throwaway ClickHouse, and gateway settings to try the agent with it.

Uses the gateway's own test data, so run it in the gateway's environment:

    CLICKHOUSE_TEST_PORT=18123 uv run --project gateway python -m agent.tests.sample_data <folder>
"""

import json
import os
import sys
from pathlib import Path

from gateway.tests.conftest import PASSWORD, connect_as_root, create_sample, make_manifest, make_semantic_manifest

DATABASE = "agent_sample"


def main(folder: Path) -> None:
    port = int(os.environ["CLICKHOUSE_TEST_PORT"])
    folder.mkdir(parents=True, exist_ok=True)
    root = connect_as_root(port)
    create_sample(root, DATABASE)
    root.close()
    manifest = folder / "manifest.json"
    manifest.write_text(json.dumps(make_manifest(DATABASE)))
    metrics = folder / "semantic_manifest.json"
    metrics.write_text(json.dumps(make_semantic_manifest(DATABASE)))
    settings = folder / "gateway.env"
    settings.write_text(
        "GATEWAY_ENGINE=clickhouse\n"
        "GATEWAY_AUDIENCE=account\n"
        "GATEWAY_ACCOUNT_COLUMN=account_id\n"
        "GATEWAY_ACCOUNT_ID=acme\n"
        f'GATEWAY_MANIFEST="{manifest}"\n'
        "CLICKHOUSE_HOST=127.0.0.1\n"
        f"CLICKHOUSE_PORT={port}\n"
        f"CLICKHOUSE_USER={DATABASE}_ro\n"
        f"CLICKHOUSE_PASSWORD={PASSWORD}\n"
    )
    print(settings)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
