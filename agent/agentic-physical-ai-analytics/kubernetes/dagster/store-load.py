"""
Fill the store on a new cluster: launch a backfill of every asset and partition, as Materialize all does.

Experiment partitions come from the metadata database, so on a new cluster there are none yet. The
metadata/experiments asset runs first: it seeds the database with the experiment configs and adds a
partition for each. The backfill then covers every experiment.

Tilt pipes this script into the Dagster webserver pod, so it needs only the standard library and reaches
Dagster's GraphQL API on localhost. It does nothing when every asset is already materialized in every
partition, or when a backfill is already running, so restarting Tilt does not download the dataset again.
A store that is only partly filled, such as after a failed run, gets a new backfill.
"""

import json
import logging
import sys
import time
import urllib.request
from typing import Any

GRAPHQL_URL = "http://localhost:80/graphql"
logger = logging.getLogger(__name__)
CODE_LOCATION_TIMEOUT_SECONDS = 600
EXPERIMENTS_TIMEOUT_SECONDS = 600
EXPERIMENTS_KEY = ["metadata", "experiments"]


def graphql(query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
    request = urllib.request.Request(
        GRAPHQL_URL,
        json.dumps({"query": query, "variables": variables or {}}).encode(),
        {"Content-Type": "application/json"},
    )
    # GRAPHQL_URL is a fixed http:// address, never a file: or custom scheme
    with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310
        body = json.load(response)
    if body.get("errors"):
        message = f"GraphQL errors: {body['errors']}"
        raise RuntimeError(message)
    return body["data"]


ASSET_NODES_QUERY = """
query {
    assetNodes {
        assetKey { path }
        isPartitioned
        partitionStats { numMaterialized numPartitions }
        assetMaterializations(limit: 1) { timestamp }
    }
}
"""


def load_asset_nodes() -> list[dict[str, Any]]:
    """Wait until the store-build code location is loaded and return its assets."""
    deadline = time.monotonic() + CODE_LOCATION_TIMEOUT_SECONDS
    while True:
        try:
            nodes = graphql(ASSET_NODES_QUERY)["assetNodes"]
        except OSError as error:
            nodes = []
            logger.info(f"Waiting for the Dagster webserver: {error}")
        if nodes:
            return nodes
        if time.monotonic() > deadline:
            message = "The store-build code location has no assets; check the code server in the Tilt UI"
            raise RuntimeError(message)
        time.sleep(5)


def is_materialized(node: dict[str, Any]) -> bool:
    if node["isPartitioned"]:
        stats = node["partitionStats"]
        return (
            stats is not None
            and stats["numPartitions"] > 0
            and stats["numMaterialized"] == stats["numPartitions"]
        )
    return bool(node["assetMaterializations"])


def running_backfill_ids() -> list[str]:
    result = graphql(
        """
        query {
            partitionBackfillsOrError(status: REQUESTED) {
                ... on PartitionBackfills { results { id } }
                ... on PythonError { message }
            }
        }
        """,
    )["partitionBackfillsOrError"]
    if "message" in result:
        raise RuntimeError(result["message"])
    return [backfill["id"] for backfill in result["results"]]


def launch_backfill(asset_keys: list[list[str]], title: str) -> str:
    result = graphql(
        """
        mutation ($backfillParams: LaunchBackfillParams!) {
            launchPartitionBackfill(backfillParams: $backfillParams) {
                __typename
                ... on LaunchBackfillSuccess { backfillId }
                ... on Error { message }
            }
        }
        """,
        {
            "backfillParams": {
                "assetSelection": [{"path": path} for path in asset_keys],
                "allPartitions": True,
                "title": title,
            },
        },
    )["launchPartitionBackfill"]
    if result["__typename"] != "LaunchBackfillSuccess":
        message = f"{result['__typename']}: {result.get('message')}"
        raise RuntimeError(message)
    return result["backfillId"]


def wait_for_backfill(backfill_id: str, timeout_seconds: int) -> None:
    query = """
    query ($backfillId: String!) {
        partitionBackfillOrError(backfillId: $backfillId) {
            ... on PartitionBackfill { status }
            ... on PythonError { message }
        }
    }
    """
    deadline = time.monotonic() + timeout_seconds
    while True:
        result = graphql(query, {"backfillId": backfill_id})["partitionBackfillOrError"]
        if "message" in result:
            raise RuntimeError(result["message"])
        if result["status"] in {"COMPLETED", "COMPLETED_SUCCESS"}:
            return
        if result["status"] in {"FAILED", "CANCELED", "COMPLETED_FAILED"}:
            message = f"Backfill {backfill_id} ended {result['status']}: http://localhost:3000/runs/b/{backfill_id}"
            raise RuntimeError(message)
        if time.monotonic() > deadline:
            message = f"Backfill {backfill_id} still runs after {timeout_seconds} s"
            raise RuntimeError(message)
        time.sleep(5)


def main() -> None:
    nodes = load_asset_nodes()
    experiments = next(
        node for node in nodes if node["assetKey"]["path"] == EXPERIMENTS_KEY
    )
    if not is_materialized(experiments):
        if running_backfill_ids():
            logger.info(
                "A backfill is already running; run store-load again when it ends",
            )
            return
        logger.info(
            "Seeding the metadata database and adding the experiment partitions",
        )
        wait_for_backfill(
            launch_backfill([EXPERIMENTS_KEY], "Seed experiments (Tilt store-load)"),
            EXPERIMENTS_TIMEOUT_SECONDS,
        )
        nodes = load_asset_nodes()
    missing = [
        "/".join(node["assetKey"]["path"])
        for node in nodes
        if not is_materialized(node)
    ]
    if not missing:
        logger.info(
            f"The store is filled: all {len(nodes)} assets are materialized in every partition. Nothing to do.",
        )
        return
    backfill_ids = running_backfill_ids()
    if backfill_ids:
        logger.info(
            f"A backfill is already running: http://localhost:3000/runs/b/{backfill_ids[0]}",
        )
        return
    logger.info(f"Not yet materialized: {', '.join(missing)}")
    backfill_id = launch_backfill(
        [node["assetKey"]["path"] for node in nodes],
        "Fill the store (Tilt store-load)",
    )
    logger.info(
        f"Launched a backfill of all {len(nodes)} assets; it takes several minutes on a new cluster.",
    )
    logger.info(f"Follow it at http://localhost:3000/runs/b/{backfill_id}")


if __name__ == "__main__":
    # Tilt shows the messages as they are, in the store-load resource's log
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    try:
        main()
    except RuntimeError as error:
        logger.error(error)  # noqa: TRY400
        sys.exit(1)
