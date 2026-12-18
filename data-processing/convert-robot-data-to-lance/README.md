# Convert Robot Data to Lance

## Data Flow

```mermaid
flowchart LR
  subgraph Sources["Source data"]
    LeRobotFiles["LeRobot v3<br/>Parquet + MP4"]
    McapFiles["MCAP<br/>ROS 2, Protobuf, JSON"]
    RrdFiles["Rerun RRD"]
  end

  subgraph Converters["Converters: read one format each"]
    LeRobotConverter["LeRobot converter"]
    McapConverter["MCAP converter"]
    RrdConverter["RRD converter"]
  end

  subgraph Library["Shared library"]
    Session["Session flow<br/>IDs, episodes, session row"]
    Video["Video encoder<br/>AV1 clips, keyframe aligned"]
    Writer["Table writer<br/>the only code that writes tables"]
    Extension["Python extension, Rust<br/>image decode, pixel conversion,<br/>Arrow batches"]
  end

  Schemas["recording-lance core, Rust<br/>schemas, readers"]
  RustServices["Rust services"]

  subgraph Output["Lance tables"]
    Tables["sessions, episodes, signals, timeseries,<br/>video_segments, video_frames, logs, point_clouds"]
  end

  LeRobotFiles --> LeRobotConverter
  McapFiles --> McapConverter
  RrdFiles --> RrdConverter
  LeRobotConverter --> Session
  McapConverter --> Session
  RrdConverter --> Session
  Session --> Video
  Session --> Writer
  Video --> Writer
  Extension -.-> Video
  Extension -.-> Writer
  Schemas -. "schemas" .-> Extension
  Writer --> Tables
  Tables --> RustServices
  Schemas -. "readers" .-> RustServices
```

## Schemas and Readers

recording-lance is a Cargo workspace with two crates:

| Crate | Contents |
| --- | --- |
| [`recording-lance-core`](recording-lance/rust/core) | The table schemas and `SCHEMA_VERSION`, the one definition of the tables; with the `reader` feature, readers on the lance crate for Rust services |
| [`recording-lance-python`](recording-lance/rust/python) | The `recording_lance._core` Python extension: hands the core's schemas to Python, and does image decoding, frame bookkeeping and Arrow batch building |

- Every session row records its `schema_version`. Columns are only added; renaming or removing one, or changing its type, needs a new major version, and readers refuse sessions of another major version.
- The contract test checks the Python writer against the Rust readers: [`write-contract-store.sh`](recording-lance/scripts/write-contract-store.sh) converts every sample into one store, and `RECORDING_LANCE_CONTRACT_STORE=<store> cargo test --workspace --all-features` reads it back. CI runs both.
- The Rust `lance` crate and Python `pylance` stay on the same release, and Arrow on the version that `lance` uses.

## Table Layout

```mermaid
erDiagram
    sessions ||--o{ episodes : "has"
    sessions ||--o{ signals : "declares"
    episodes ||--o{ timeseries : "has samples"
    signals ||--o{ timeseries : "describes"
    episodes ||--o{ video_segments : "has clips"
    video_segments ||--|{ video_frames : "holds frames"
    episodes ||--o{ logs : "has log lines"
    episodes ||--o{ point_clouds : "has scans"

    sessions {
        string session_id PK
        string source_format "lerobot_v3, mcap or rrd"
        string source_uri
        string origin "simulation or real_world"
        string platform_id
        string platform_type
        string recording_id
        float64 frame_rate_hz
        int64 start_timestamp_ns
        int64 end_timestamp_ns
        string schema_version
        timestamp ingested_at "UTC, ns"
        string metadata_json
    }
    episodes {
        string episode_id PK "session_id/000000"
        string session_id FK
        int64 episode_index
        string task
        int64 start_timestamp_ns
        int64 end_timestamp_ns
        int64 frame_count
    }
    signals {
        string session_id PK, FK
        string signal PK
        string source_message_type
        list_string value_names "e.g. joint names"
    }
    timeseries {
        string session_id FK
        string episode_id FK
        string signal FK
        int64 timestamp_ns "ns, source clock"
        int64 source_frame_index "LeRobot only"
        list_float64 values
    }
    video_segments {
        string segment_id PK
        string session_id FK
        string episode_id FK
        string camera
        int64 segment_index
        int64 start_timestamp_ns
        int64 end_timestamp_ns
        int64 frame_count
        string container "mp4"
        string codec "av1"
        int32 width_px
        int32 height_px
        blob clip "MP4 bytes"
    }
    video_frames {
        string session_id FK
        string episode_id FK
        string camera
        int64 frame_index
        int64 timestamp_ns "ns, source clock"
        string segment_id FK
        int64 frame_index_in_segment "position in clip"
        int64 presentation_timestamp_us "presentation time in clip, us"
        bool is_keyframe
    }
    logs {
        string session_id FK
        string episode_id FK
        int64 timestamp_ns "ns, source clock"
        string source "topic or entity path"
        string level "trace, debug, info, warn, error or fatal"
        string logger "e.g. ROS node name"
        string message
        string fields_json "rest of a structured line"
    }
    point_clouds {
        string session_id FK
        string episode_id FK
        int64 timestamp_ns "ns, source clock"
        string source "topic"
        string frame_id
        int64 point_count
        int32 point_step "bytes per point"
        string point_fields_json "name, offset, type, count per field"
        blob points "packed little-endian points"
    }
```

- `logs` holds log lines the robot recorded: ROS 2 `rcl_interfaces/msg/Log`, ROS 1 `rosgraph_msgs/Log` and `foxglove.Log` in MCAP, and `TextLog` in RRD. Logs of the services that process recordings go to the logging stack, not here.
- `point_clouds` holds one row per scan from `sensor_msgs/PointCloud2` and `foxglove.PointCloud` in MCAP, with the points in a Lance blob column like the video clips. Recordings without logs or point clouds get these tables empty.
