import io
import logging
import ssl
import urllib.request
import zipfile
from pathlib import Path

import certifi

logger = logging.getLogger(__name__)

MOVIELENS_URL = "https://files.grouplens.org/datasets/movielens/ml-1m.zip"


def download_movielens(directory: Path) -> Path:
    """Download one million ratings from 6,040 people, collected by GroupLens."""
    movielens_directory = directory / "ml-1m"
    if not movielens_directory.exists():
        logger.info(f"Downloading {MOVIELENS_URL}")
        # Some operating systems do not know the certificate authority of this site
        context = ssl.create_default_context(cafile=certifi.where())
        with urllib.request.urlopen(
            MOVIELENS_URL,
            timeout=60,
            context=context,
        ) as response:
            archive = zipfile.ZipFile(io.BytesIO(response.read()))
        archive.extractall(directory)
    return movielens_directory
