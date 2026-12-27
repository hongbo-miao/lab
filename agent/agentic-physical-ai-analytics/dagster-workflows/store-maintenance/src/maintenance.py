"""
Store upkeep, run daily: keep Lance tables fast and the store from growing without bound.

- Compact each table's small files and add rows written since the last run to its indexes.
- Tag the table versions each finding was saved against, so a finding's evidence stays readable.
- Remove table versions older than the retention, except tagged ones. A training run that must
    keep reading an old version should tag it too.
- Report raw data no experiment reads any more, and delete it only when asked.

It reads only the store: the tables found in each layer, the table versions derived/findings
records, the raw keys each experiment in canonical/experiments says it reads, and the raw layer's
index. Cached Rerun recordings are the
Rerun exporter's to expire.
"""

import json
from datetime import timedelta

import dagster as dg
import store
from pyarrow import fs
from pydantic import Field


class MaintenanceConfig(dg.Config):
    keep_versions_days: int = Field(
        default=14,
        description="Remove table versions older than this, unless tagged",
    )
    delete_unused_raw: bool = Field(
        default=False,
        description="Delete raw data that no experiment reads; otherwise only report it",
    )


# A tag per version, shared by every finding that cites it
FINDING_TAG_PREFIX = "finding-v"


def finding_versions() -> dict[str, set[int]]:
    """Table versions that findings cite, by "layer/table"."""
    try:
        findings = store.open_table("derived", "findings")
    except (FileNotFoundError, ValueError, OSError):
        return {}
    if "table_versions" not in findings.schema.names:
        return {}
    cited: dict[str, set[int]] = {}
    for row in findings.to_table(columns=["table_versions"]).to_pylist():
        for table, version in json.loads(row["table_versions"] or "{}").items():
            cited.setdefault(table, set()).add(int(version))
    return cited


def keep_finding_versions(context: dg.OpExecutionContext) -> int:
    """Tag every table version a finding cites, so cleanup keeps it; returns how many it tagged."""
    tagged = 0
    for table, versions in sorted(finding_versions().items()):
        layer, name = table.split("/", 1)
        try:
            dataset = store.open_table(layer, name)
        except (FileNotFoundError, ValueError, OSError):
            context.log.warning(f"Findings cite {table}, which is not in the store")
            continue
        existing = set(dataset.tags.list())
        available = {entry["version"] for entry in dataset.versions()}
        for version in sorted(versions):
            tag = f"{FINDING_TAG_PREFIX}{version}"
            if tag in existing:
                continue
            if version not in available:
                context.log.warning(
                    f"Findings cite {table} version {version}, which was already removed",
                )
                continue
            dataset.tags.create(tag, version)
            tagged += 1
    context.log.info(f"Tagged {tagged} table versions that findings cite")
    return tagged


def maintain_tables(context: dg.OpExecutionContext, keep_days: int) -> None:
    for layer in store.TABLE_LAYERS:
        for name in store.table_names(layer):
            dataset = store.open_table(layer, name)
            dataset.optimize.compact_files()
            dataset = store.open_table(layer, name)
            # Index creation belongs to the writer; upkeep adds new rows to the indexes there are
            dataset.optimize.optimize_indices()
            dataset = store.open_table(layer, name)
            cleanup = dataset.cleanup_old_versions(
                older_than=timedelta(days=keep_days),
                error_if_tagged_old_versions=False,
            )
            context.log.info(
                f"{layer}/{name}: version {dataset.version}, "
                f"removed {cleanup.old_versions} old versions and {cleanup.bytes_removed} bytes",
            )


def experiment_raw_keys() -> dict[str, set[str]] | None:
    """Raw keys each built experiment reads, by experiment id; None if the store cannot tell yet."""
    try:
        experiments = store.open_table("canonical", "experiments")
    except (FileNotFoundError, ValueError, OSError):
        return None
    if "raw_keys" not in experiments.schema.names:
        return None
    rows = experiments.to_table(columns=["_experiment_id", "raw_keys"]).to_pylist()
    return {row["_experiment_id"]: set(row["raw_keys"] or []) for row in rows}


def unused_raw(context: dg.OpExecutionContext, *, delete: bool) -> list[str]:
    """
    Report, or delete, raw data that no experiment reads any more; returns its raw keys.

    Raw data is unused when the experiment that fetched it has been built and no built experiment
    reads it now, such as after a source moved to a new revision. Raw data whose experiment
    has no canonical rows yet is left alone, since its build may still be running.
    """
    raw_keys_by_experiment = experiment_raw_keys()
    if raw_keys_by_experiment is None:
        context.log.warning(
            "canonical/experiments has no raw_keys column yet; skipping the raw data check",
        )
        return []
    used = set().union(*raw_keys_by_experiment.values())
    filesystem, root = store.filesystem()
    selector = fs.FileSelector(f"{root}/raw/_index", allow_not_found=True)
    unused: list[str] = []
    for info in filesystem.get_file_info(selector):
        if info.type != fs.FileType.File:
            continue
        with filesystem.open_input_stream(info.path) as stream:
            entry = json.loads(stream.read())
        raw_key = entry["raw_key"]
        if raw_key in used or entry.get("experiment_id") not in raw_keys_by_experiment:
            continue
        unused.append(raw_key)
        if delete:
            filesystem.delete_dir(f"{root}/raw/{raw_key}")
            filesystem.delete_file(info.path)
            context.log.info(f"Deleted unused raw data raw/{raw_key}")
        else:
            context.log.warning(f"No experiment reads raw/{raw_key}")
    return unused


@dg.op
def maintain_store(context: dg.OpExecutionContext, config: MaintenanceConfig) -> None:
    # Before cleanup, so no version a finding cites is removed
    keep_finding_versions(context)
    maintain_tables(context, config.keep_versions_days)
    unused_raw(context, delete=config.delete_unused_raw)


@dg.job(
    description="Compact tables, update indexes, remove old versions and report unused raw data",
)
def store_maintenance() -> None:
    maintain_store()


daily_store_maintenance = dg.ScheduleDefinition(
    job=store_maintenance,
    cron_schedule="0 3 * * *",
    default_status=dg.DefaultScheduleStatus.RUNNING,
)
