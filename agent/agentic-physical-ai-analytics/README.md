# Agentic Physical AI Analytics

```mermaid
flowchart LR
    sources["Hugging Face, S3, uploads"] --> dagster["Dagster + Ray"]
    dagster --> store["Lance tables<br/>raw, recording, canonical, derived"]
    core["recording-lance-core"] -.-> dagster & rerunExporter
    maintenance["Store maintenance"] --> store
    store --> doris["Doris"]
    postgres["Postgres<br/>experiments, annotations,<br/>start times"] <--> dagster
    postgres --> doris
    store --> mcp["MCP server"]
    store --> rerunExporter["Rerun exporter"]
    doris --> grafana["Grafana"]
    doris --> mcp
    mcp <--> agents["Agents"]
    grafana & mcp -- "links" --> rerunExporter --> rerun["Rerun viewer"]
```
