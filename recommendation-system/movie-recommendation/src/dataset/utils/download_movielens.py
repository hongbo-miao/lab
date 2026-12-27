import io
import logging
import zipfile
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)

MOVIELENS_URL = "https://files.grouplens.org/datasets/movielens/ml-1m.zip"


def download_movielens(directory: Path) -> Path:
    """Download one million ratings from 6,040 people, collected by GroupLens."""
    movielens_directory = directory / "ml-1m"
    if not movielens_directory.exists():
        logger.info(f"Downloading {MOVIELENS_URL}")
        response = httpx.get(MOVIELENS_URL, timeout=60).raise_for_status()
        zipfile.ZipFile(io.BytesIO(response.content)).extractall(directory)
    return movielens_directory
