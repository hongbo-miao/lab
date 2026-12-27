import os

import assets
import dagster as dg
from compute import JobRunner

defs = dg.Definitions(
    assets=dg.load_assets_from_modules([assets]),
    asset_checks=dg.load_asset_checks_from_modules([assets]),
    sensors=[assets.experiment_partitions_sensor],
    # kuberay in the cluster (set in the Dagster Helm values); a local process elsewhere
    resources={
        "compute": JobRunner(backend=os.environ.get("COMPUTE_BACKEND", "subprocess")),
    },
)
