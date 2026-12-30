from pathlib import Path

from dashboard import build_dashboard
from grafana_foundation_sdk.cog.encoder import JSONEncoder

if __name__ == "__main__":
    Path("output/dashboard.json").write_text(
        JSONEncoder(indent=2).encode(build_dashboard()),
    )
