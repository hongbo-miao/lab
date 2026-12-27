"""Convert an experiment's raw data into the Recording layer, one Ray task per episode."""

from compute import init_ray
from dagster_pipes import open_dagster_pipes
from experiments import get_experiment
from recording import write_recording


def main() -> None:
    with open_dagster_pipes() as pipes:
        init_ray()
        experiment = get_experiment(pipes.get_extra("experiment_id"))
        for name, metadata in write_recording(experiment).items():
            pipes.report_asset_materialization(
                asset_key=f"recording/{name}",
                metadata=metadata,
            )


if __name__ == "__main__":
    main()
