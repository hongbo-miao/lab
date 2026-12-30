import logging

import config
import httpx
from dashboard import build_dashboard
from grafana_foundation_sdk.cog.encoder import JSONEncoder
from grafana_foundation_sdk.models.resource import Manifest

logger = logging.getLogger(__name__)


def upload_to_grafana(dashboard: Manifest) -> None:
    with httpx.Client() as client:
        res = client.put(
            f"{config.GRAFANA_SERVER_URL}/apis/{dashboard.api_version}/namespaces/default/dashboards/{dashboard.metadata.name}",
            content=JSONEncoder().encode(dashboard),
            headers={
                "Authorization": f"Bearer {config.GRAFANA_SERVICE_ACCOUNT_TOKEN}",
                "Content-Type": "application/json",
            },
        )
        logger.info(res.status_code)
        logger.info(res.content)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    upload_to_grafana(build_dashboard())
