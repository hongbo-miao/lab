# Agentic Physical AI Analytics

Lets AI agents search, measure and compare recordings from robots, cars, drones and other machines, from simulation, the real world or both: find episodes, align them in time, measure where they diverge, and record findings.

Each **experiment** is one config, stored in Postgres, that says where its real and sim data comes from, its format, and how to segment, pair and compare it. The first, [`lekiwi-paraflex`](dagster-workflows/store-build/experiments/lekiwi-paraflex.yaml), is [Maxwell-HSU/sim-real-cotrain-data](https://huggingface.co/datasets/Maxwell-HSU/sim-real-cotrain-data): 100 real and 300 Isaac Sim episodes of a LeKiwi arm, in LeRobot v3 format. The store build seeds Postgres from the YAML files in [`dagster-workflows/store-build/experiments/`](dagster-workflows/store-build/experiments).

Data is stored as Lance tables in a RustFS bucket, with metadata people edit in Postgres, processed by Dagster and KubeRay, queried through Apache Doris, and served to agents by a Rust MCP server. Everything runs in a kind cluster through Tilt.

## Setup

```bash
just kind-up
just tilt-up
```

When Dagster is up, Tilt's `store-load` resource fills the store by starting a Dagster backfill of every asset, the same as **Materialize all**. On a new cluster this downloads about 1 GB and takes several minutes; follow it at <http://localhost:3000/overview/backfills>. Until it finishes, Doris has no tables and Grafana is empty. When the store is already filled or a backfill is running, `store-load` does nothing. The data lasts until `just kind-down`.

Check that the data loaded:

```bash
just store-list
```

Connect Claude Code, then ask it to call `list_experiments`:

```bash
claude mcp add --transport http agentic-physical-ai-analytics http://localhost:8080/mcp
```

| UI | URL |
| --- | --- |
| Tilt | <http://localhost:10350> |
| Dagster | <http://localhost:3000> |
| Grafana | <http://localhost:3001> (`admin` / `passw0rd` to edit) |
| MCP server | <http://localhost:8080/mcp> |
| Open a pair in Rerun | <http://localhost:8090/open?experiment=lekiwi-paraflex> |
| RustFS console | <http://localhost:9001> (`rustfs_admin` / `passw0rd`) |
| Doris | `mysql -h 127.0.0.1 -P 9030 -u root`; web UI <http://localhost:8030> |
| Postgres | `psql postgresql://postgres:passw0rd@localhost:5432/metadata` |

Don't run `tilt trigger`: change a file, and Tilt rebuilds what uses it.

## Components

| Component | Does |
| --- | --- |
| RustFS | S3 bucket `agentic-physical-ai-analytics` holding the raw files and the Lance tables |
| Postgres | Metadata people and the app edit: `experiments` and `annotations` (tags, description, status per experiment, session or episode) |
| Dagster + KubeRay | Batch jobs; heavy steps run as short-lived Ray clusters |
| [`dagster-workflows/store-build`](dagster-workflows/store-build) (Python) | Dagster code location that builds the raw, recording, canonical and derived layers |
| [`dagster-workflows/store-maintenance`](dagster-workflows/store-maintenance) (Python) | Dagster code location for daily store upkeep: tags the table versions findings cite, compacts tables, updates indexes, removes other old versions, reports raw data no experiment reads |
| [`recording-lance`](recording-lance) (Rust, Python) | The recording layer's library: table schemas and a Rust reader in `recording-lance-core`, and the Python writer store-build's converters use |
| [`mcp-server`](mcp-server) (Rust) | Agent tools; `query` runs on Doris, and per-episode tools use DuckDB with the `lance` extension |
| [`rerun-exporter`](rerun-exporter) (Rust) | Exports episodes to Rerun: builds a recording from the Lance tables on request, reads the AV1 video clips with `recording-lance-core` and joins them with ffmpeg, caches it, and serves it to the Rerun viewer; deletes cached recordings older than `RECORDING_CACHE_DAYS` |
| Grafana | Dashboards over Doris; episode links open in Rerun |
| Apache Doris | Shared, read-only SQL over the Lance tables through its Lance catalog, joined with Postgres through a JDBC catalog |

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

## Store

Each table is a Lance dataset at `s3://agentic-physical-ai-analytics/<layer>/<table>.lance`. Canonical and derived tables are shared by all experiments, and every row has `_experiment_id`; recording tables hold sessions, shared by every experiment that reads the same raw data. In Doris the tables are `canonical.main.<table>` and `derived.main.<table>`.

Columns the pipeline adds start with an underscore; columns copied from the source keep plain names. In canonical and derived tables only `_experiment_id`, `_episode_id` and `_producer_version` do. Times in Lance are relative to the episode's start (`_relative_time_ns`, `t_s`).

| Layer | Tables |
| --- | --- |
| raw | Source files as downloaded, one folder per version |
| recording | `sessions`, `episodes`, `signals`, `timeseries`, `video_segments` (AV1 clips), `video_frames`, `logs`, `point_clouds`; a converter per raw format writes them, LeRobot v3 for now |
| canonical | `experiments`, `episodes`, `frames` (one named column per signal), `video_refs`, `signal_dictionary`, built from the recording tables |
| derived | `phases`, `events`, `phase_stats`, `signal_stats`, `pairs`, `phase_embeddings`, `episode_cards`, `findings`, and cached `recordings/*.rrd` |

### Metadata

Each field has one home. What comes from the recordings stays in Lance. What people and the app edit is in Postgres: `experiments` (the configs) and `annotations` (tags, description and status for an experiment, session or episode, keyed by its id in Lance). `recording_episodes` holds an episode's real `start_time_ns` (UTC), when it is known; LeRobot does not record it. Doris reads Postgres as `metadata.public.<table>`, so one query joins both, like this:

```sql
SELECT e._episode_id, e.domain, a.tags, a.description
FROM canonical.main.episodes e
JOIN metadata.public.annotations a ON a.target_kind = 'episode' AND a.target_id = e._episode_id
```

The store build seeds `experiments` itself. Its `metadata/experiments` asset adds the bundled YAML configs that Postgres lacks, keeping any experiment already there, since people may have edited it, and gives each experiment a partition. `store-load` runs it before the first backfill. Experiments added later in Postgres get a partition from the `experiment_partitions_sensor` within a minute. To replace a stored experiment with its file, run `just experiment-upsert experiments/<name>.yaml` in `dagster-workflows/store-build`.

Assets are partitioned by experiment, so a run rewrites only that experiment's rows. Each consumer has its own RustFS user with least access; agents never get storage credentials.

An episode span is addressed as `episode://<experiment id>/real/<dataset>/ep_0025@3.10-4.20`.

## Agent tools

| Tool | Does |
| --- | --- |
| `list_experiments`, `describe_schema` | What experiments, tables, signals and phases exist |
| `query` | One read-only `SELECT` on Doris (60 s timeout, 1 GiB memory limit) |
| `search_episodes`, `find_similar` | Full-text search and video-embedding search over episodes |
| `find_counterparts` | Closest episodes in the other domain |
| `align`, `compare_signals`, `compare_video`, `find_divergence` | Phase alignment, per-phase signal and video differences, first divergent phase; each signal's delay between real and sim is found and taken out before measuring |
| `render_overlay` | PNG of one signal, real vs time-warped sim |
| `open_in_rerun` | Link that opens real and sim episodes side by side in Rerun |
| `save_finding` | Append a finding to `derived.findings`, with the version of every table it was based on; upkeep keeps those versions |

## Development

```bash
cd dagster-workflows/store-build && uv sync --dev && uv run poe test
```

```bash
cd dagster-workflows/store-maintenance && uv sync --dev && uv run poe test
```

```bash
cd recording-lance && uv sync --dev && uv run poe test && uv run poe test-rust
```

The Rerun exporter's tests need `ffmpeg` on the `PATH`:

```bash
cd rerun-exporter && cargo test
```

```bash
cd mcp-server && cargo test
```

## Later

- VLM captions per phase; comparing populations of episodes, not only single pairs; export of training sets to LeRobot.
- More formats (MCAP, rosbag) and segmentation methods.
- Per-caller roles in the MCP server and Doris.
