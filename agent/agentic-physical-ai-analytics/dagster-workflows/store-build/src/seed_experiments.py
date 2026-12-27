"""
Write one experiment config, YAML on stdin, to the metadata database.

An experiment already there is kept, since people may have edited it, unless --overwrite:
python src/seed_experiments.py [--overwrite] < experiments/lekiwi-paraflex.yaml
"""

import argparse
import logging
import sys

import yaml
from experiments import Experiment, database_url, write_database

logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    url = database_url()
    if not url:
        message = "METADATA_DATABASE_URL is not set"
        raise SystemExit(message)
    experiment = Experiment.model_validate(yaml.safe_load(sys.stdin))
    written = write_database(url, experiment, overwrite=args.overwrite)
    logger.info(
        "%s (%s): %s",
        experiment.name,
        experiment.id,
        "written" if written else "already in the database, kept",
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()
