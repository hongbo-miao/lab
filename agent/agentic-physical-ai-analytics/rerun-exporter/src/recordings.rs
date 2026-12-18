//! Build Rerun recordings of a real episode and its sim counterpart from the Lance tables.

use std::collections::{BTreeMap, HashMap};
use std::fmt;

use anyhow::{Context, Result};
use duckdb::{Connection, OptionalExt, params};
use rerun::blueprint::components::PanelState;
use rerun::blueprint::{
    Blueprint, BlueprintActivation, BlueprintPanel, ContainerLike, Grid, Horizontal,
    SelectionPanel, Spatial2DView, Tabs, TextLogView, TimePanel, TimeSeriesView, Vertical,
};
use rerun::components::VideoTimestamp;
use rerun::{
    AssetVideo, MediaType, RecordingStream, Scalars, SeriesLines, TextLog, TimeColumn,
    VideoFrameReference,
};
use serde::Serialize;
use serde_json::json;
use sha2::{Digest, Sha256};

use crate::store::{Store, identifier};
use crate::video;

/// A request that names something the store does not have; answered with 404.
#[derive(Debug)]
pub struct NotFound(pub String);

impl fmt::Display for NotFound {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(&self.0)
    }
}

impl std::error::Error for NotFound {}

fn not_found<T>(message: impl Into<String>) -> Result<T> {
    Err(NotFound(message.into()).into())
}

const APPLICATION_ID: &str = "agentic-physical-ai-analytics";
const EPISODE_TIMELINE: &str = "episode_time";
/// Sim times stretched phase by phase onto the real episode's clock
const ALIGNED_TIMELINE: &str = "aligned_time";
/// Bump when the recording's content or layout changes, so cached recordings are rebuilt
const RECORDING_VERSION: &str = "5";
/// Rows a recording is built from: by episode, and by experiment. Recording-layer clips never
/// change in place
const EPISODE_TABLES: [(&str, &str); 4] = [
    ("canonical", "episodes"),
    ("canonical", "frames"),
    ("canonical", "video_refs"),
    ("derived", "phases"),
];
const EXPERIMENT_TABLES: [(&str, &str); 2] = [
    ("canonical", "experiments"),
    ("canonical", "signal_dictionary"),
];
/// Columns that order these tables' rows, so the hash does not depend on file layout
const ROW_ORDER: [&str; 7] = [
    "_experiment_id",
    "_episode_id",
    "frame_index",
    "phase_index",
    "camera",
    "column",
    "kind",
];

/// The episodes a recording shows: a real episode, a sim episode, or both.
#[derive(Clone, Debug, Default, PartialEq, Serialize)]
pub struct Episodes {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub real: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub sim: Option<String>,
}

impl Episodes {
    /// (label, episode id), real first.
    pub fn labeled(&self) -> Vec<(&'static str, &str)> {
        [("real", &self.real), ("sim", &self.sim)]
            .into_iter()
            .filter_map(|(label, episode)| episode.as_deref().map(|id| (label, id)))
            .collect()
    }
}

fn color(label: &str) -> [u8; 3] {
    if label == "real" {
        [37, 99, 235]
    } else {
        [234, 88, 12]
    }
}

fn resolve_experiment_id(connection: &Connection, id_or_name: &str) -> Result<String> {
    let id = connection
        .query_row(
            "SELECT _experiment_id FROM canonical.main.experiments \
            WHERE _experiment_id = ? OR name = ? LIMIT 1",
            params![id_or_name, id_or_name],
            |row| row.get(0),
        )
        .optional()?;
    match id {
        Some(id) => Ok(id),
        None => not_found(format!("Unknown experiment {id_or_name}")),
    }
}

fn pick_pair(
    connection: &Connection,
    real_episode_id: &str,
    sim_episode_id: &str,
    experiment: &str,
) -> Result<(String, String)> {
    if !real_episode_id.is_empty() && !sim_episode_id.is_empty() {
        return Ok((real_episode_id.to_string(), sim_episode_id.to_string()));
    }
    let experiment_id = if experiment.is_empty() {
        String::new()
    } else {
        resolve_experiment_id(connection, experiment)?
    };
    let pair = connection
        .query_row(
            "SELECT real_episode_id, sim_episode_id FROM derived.main.pairs \
            WHERE (? = '' OR _experiment_id = ?) AND (? = '' OR real_episode_id = ?) \
            ORDER BY rank, trajectory_rmse LIMIT 1",
            params![
                experiment_id,
                experiment_id,
                real_episode_id,
                real_episode_id
            ],
            |row| Ok((row.get(0)?, row.get(1)?)),
        )
        .optional()?;
    match pair {
        Some(pair) => Ok(pair),
        None => not_found(format!(
            "No pair found for {}",
            if real_episode_id.is_empty() {
                "any real episode"
            } else {
                real_episode_id
            }
        )),
    }
}

/// The episodes to show. One sim episode is shown alone. A real episode gets its closest sim
/// episode, or is shown alone if it has none. With no episode, the experiment's top pair is shown.
pub fn resolve_episodes(
    connection: &Connection,
    real_episode_id: &str,
    sim_episode_id: &str,
    experiment: &str,
) -> Result<Episodes> {
    if !sim_episode_id.is_empty() && real_episode_id.is_empty() {
        return Ok(Episodes {
            real: None,
            sim: Some(sim_episode_id.to_string()),
        });
    }
    match pick_pair(connection, real_episode_id, sim_episode_id, experiment) {
        Ok((real, sim)) => Ok(Episodes {
            real: Some(real),
            sim: Some(sim),
        }),
        Err(error) if error.is::<NotFound>() && !real_episode_id.is_empty() => Ok(Episodes {
            real: Some(real_episode_id.to_string()),
            sim: None,
        }),
        Err(error) => Err(error),
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct Phase {
    pub index: i64,
    pub name: String,
    pub t0_s: f64,
    pub t1_s: f64,
}

fn read_phases(connection: &Connection, episode_id: &str) -> Result<Vec<Phase>> {
    connection
        .prepare(
            "SELECT phase_index, phase, t0_s, t1_s FROM derived.main.phases \
            WHERE _episode_id = ? ORDER BY phase_index",
        )?
        .query_map([episode_id], |row| {
            Ok(Phase {
                index: row.get(0)?,
                name: row.get(1)?,
                t0_s: row.get(2)?,
                t1_s: row.get(3)?,
            })
        })?
        .collect::<Result<_, _>>()
        .map_err(Into::into)
}

/// Matching boundaries of the shared phases: sim times and their real times.
pub fn phase_breaks(real_phases: &[Phase], sim_phases: &[Phase]) -> (Vec<f64>, Vec<f64>) {
    let sim_by_name: HashMap<&str, &Phase> = sim_phases
        .iter()
        .map(|phase| (phase.name.as_str(), phase))
        .collect();
    let mut real_sorted: Vec<&Phase> = real_phases.iter().collect();
    real_sorted.sort_by_key(|phase| phase.index);
    let mut sim_breaks: Vec<f64> = Vec::new();
    let mut real_breaks: Vec<f64> = Vec::new();
    for real in real_sorted {
        let Some(sim) = sim_by_name.get(real.name.as_str()) else {
            continue;
        };
        for (sim_time, real_time) in [(sim.t0_s, real.t0_s), (sim.t1_s, real.t1_s)] {
            // Keep both sides increasing so the mapping stays one to one
            let increasing = match (sim_breaks.last(), real_breaks.last()) {
                (Some(&last_sim), Some(&last_real)) => sim_time > last_sim && real_time > last_real,
                _ => true,
            };
            if increasing {
                sim_breaks.push(sim_time);
                real_breaks.push(real_time);
            }
        }
    }
    (sim_breaks, real_breaks)
}

/// Map sim times onto the real clock; outside the shared phases, shift without stretching.
pub fn align_times(times_s: &[f64], sim_breaks: &[f64], real_breaks: &[f64]) -> Vec<f64> {
    let (Some(&sim_first), Some(&sim_last)) = (sim_breaks.first(), sim_breaks.last()) else {
        return times_s.to_vec();
    };
    if sim_breaks.len() < 2 {
        return times_s.to_vec();
    }
    let (real_first, real_last) = (real_breaks[0], real_breaks[real_breaks.len() - 1]);
    times_s
        .iter()
        .map(|&time| {
            if time < sim_first {
                return real_first + (time - sim_first);
            }
            if time > sim_last {
                return real_last + (time - sim_last);
            }
            // The segment holding this time; breaks increase strictly
            let upper = sim_breaks
                .partition_point(|&value| value < time)
                .clamp(1, sim_breaks.len() - 1);
            let (x0, x1) = (sim_breaks[upper - 1], sim_breaks[upper]);
            let (y0, y1) = (real_breaks[upper - 1], real_breaks[upper]);
            y0 + (time - x0) * (y1 - y0) / (x1 - x0)
        })
        .collect()
}

/// The experiments row a recording needs.
pub struct Experiment {
    pub id: String,
    pub cameras: Vec<String>,
    pub comparison_signals: Vec<String>,
}

fn episode_experiment(connection: &Connection, episode_id: &str) -> Result<Experiment> {
    let experiment_id: Option<String> = connection
        .query_row(
            "SELECT _experiment_id FROM canonical.main.episodes WHERE _episode_id = ? LIMIT 1",
            [episode_id],
            |row| row.get(0),
        )
        .optional()?;
    let Some(experiment_id) = experiment_id else {
        return not_found(format!("Unknown episode {episode_id}"));
    };
    let (cameras, signals): (String, String) = connection
        .query_row(
            "SELECT CAST(to_json(coalesce(cameras, [])) AS VARCHAR), \
            CAST(to_json(coalesce(comparison_signals, [])) AS VARCHAR) \
            FROM canonical.main.experiments WHERE _experiment_id = ?",
            [&experiment_id],
            |row| Ok((row.get(0)?, row.get(1)?)),
        )
        .with_context(|| format!("experiment {experiment_id} of episode {episode_id}"))?;
    Ok(Experiment {
        id: experiment_id,
        cameras: serde_json::from_str(&cameras)?,
        comparison_signals: serde_json::from_str(&signals)?,
    })
}

fn column_names(connection: &Connection, layer: &str, name: &str) -> Result<Vec<String>> {
    connection
        .prepare(&format!(
            "SELECT column_name FROM (DESCRIBE {layer}.main.{name})"
        ))?
        .query_map([], |row| row.get(0))?
        .collect::<Result<_, _>>()
        .map_err(Into::into)
}

/// Group signal columns by their quantity from the signal dictionary, in signal order.
fn signal_quantities(
    connection: &Connection,
    experiment_id: &str,
    signals: &[String],
) -> Result<Vec<(String, Vec<String>)>> {
    let quantity_of: HashMap<String, String> = connection
        .prepare(
            "SELECT \"column\", quantity FROM canonical.main.signal_dictionary \
            WHERE _experiment_id = ?",
        )?
        .query_map([experiment_id], |row| Ok((row.get(0)?, row.get(1)?)))?
        .collect::<Result<_, _>>()?;
    let mut groups: Vec<(String, Vec<String>)> = Vec::new();
    for signal in signals {
        let quantity = quantity_of
            .get(signal)
            .cloned()
            .unwrap_or_else(|| "other".to_string());
        match groups.iter_mut().find(|(name, _)| *name == quantity) {
            Some((_, members)) => members.push(signal.clone()),
            None => groups.push((quantity, vec![signal.clone()])),
        }
    }
    Ok(groups)
}

/// Cameras, if any, side by side on top; below, one tab per quantity with a plot per signal.
pub fn layout(
    episodes: &Episodes,
    signal_groups: &[(String, Vec<String>)],
    camera_names: &[String],
) -> Blueprint {
    let labeled = episodes.labeled();
    let cameras: Vec<ContainerLike> = camera_names
        .iter()
        .flat_map(|camera| {
            labeled.iter().map(move |(label, episode_id)| {
                let short = episode_id.rsplit('/').next().unwrap_or(episode_id);
                Spatial2DView::new(format!("{label} {camera}: {short}"))
                    .with_origin(format!("{label}/cameras/{camera}"))
                    .into()
            })
        })
        .collect();
    let mut quantity_tabs: Vec<ContainerLike> = signal_groups
        .iter()
        .map(|(quantity, signals)| {
            Grid::new(signals.iter().map(|signal| {
                TimeSeriesView::new(signal.clone())
                    .with_origin(format!("signals/{signal}"))
                    .into()
            }))
            .with_grid_columns(signals.len().min(3) as u32)
            .with_name(quantity.replace('_', " "))
            .into()
        })
        .collect();
    let signal_views: ContainerLike = if quantity_tabs.len() == 1 {
        quantity_tabs.remove(0)
    } else {
        Tabs::new(quantity_tabs).into()
    };
    let phase_starts = TextLogView::new("phase starts")
        .with_origin("/")
        .with_contents(labeled.iter().map(|(label, _)| format!("{label}/phases")));
    let plots = Horizontal::new([signal_views, phase_starts.into()]).with_column_shares([4.0, 1.0]);
    let root: ContainerLike = if cameras.is_empty() {
        plots.into()
    } else {
        Vertical::new([Horizontal::new(cameras).into(), plots.into()])
            .with_row_shares([2.0, 3.0])
            .into()
    };
    Blueprint::new(root)
        .with_time_panel(TimePanel::new().with_timeline(ALIGNED_TIMELINE))
        .with_blueprint_panel(BlueprintPanel::new().with_state(PanelState::Collapsed))
        .with_selection_panel(SelectionPanel::new().with_state(PanelState::Collapsed))
}

/// Where cached recordings live in the store; the exporter is the only writer and expires them
pub const RECORDINGS_FOLDER: &str = "derived/recordings";

pub fn recording_path(key: &str) -> String {
    format!("{RECORDINGS_FOLDER}/{key}.rrd")
}

/// Hash of the rows where column = value, independent of how the table stores them.
fn rows_digest(
    connection: &Connection,
    layer: &str,
    name: &str,
    column: &str,
    value: &str,
) -> Result<String> {
    let columns = column_names(connection, layer, name)?;
    let order: Vec<String> = ROW_ORDER
        .iter()
        .filter(|key| columns.iter().any(|column| column == *key))
        .map(|key| format!("t.{}", identifier(key)))
        .collect();
    let order_by = if order.is_empty() {
        String::new()
    } else {
        format!(" ORDER BY {}", order.join(", "))
    };
    let text: String = connection.query_row(
        &format!(
            "SELECT CAST(coalesce(to_json(list(t{order_by})), '[]') AS VARCHAR) \
            FROM (SELECT * FROM {layer}.main.{name} WHERE {} = ?) t",
            identifier(column)
        ),
        [value],
        |row| row.get(0),
    )?;
    Ok(hex::encode(Sha256::digest(text.as_bytes())))
}

/// Content hash of what a recording shows. It changes only when these episodes' rows change, so
/// rewriting other episodes or experiments keeps cached recordings valid.
pub fn recording_key(
    connection: &Connection,
    episodes: &Episodes,
    signals: &[String],
) -> Result<String> {
    let labeled = episodes.labeled();
    let first = labeled.first().map(|(_, id)| *id).unwrap_or_default();
    let experiment_id = first.split('/').next().unwrap_or_default();
    let mut episode_ids: Vec<&str> = labeled.iter().map(|(_, id)| *id).collect();
    episode_ids.sort_unstable();
    let mut digests = BTreeMap::new();
    for (layer, name) in EPISODE_TABLES {
        for episode in &episode_ids {
            digests.insert(
                format!("{layer}/{name}/{episode}"),
                rows_digest(connection, layer, name, "_episode_id", episode)?,
            );
        }
    }
    for (layer, name) in EXPERIMENT_TABLES {
        digests.insert(
            format!("{layer}/{name}"),
            rows_digest(connection, layer, name, "_experiment_id", experiment_id)?,
        );
    }
    let payload = json!({
        "version": RECORDING_VERSION,
        "episodes": episodes,
        "signals": signals,
        "rows": digests,
    });
    Ok(hex::encode(Sha256::digest(payload.to_string().as_bytes()))[..32].to_string())
}

fn time_columns(times_s: &[f64], to_aligned: &dyn Fn(&[f64]) -> Vec<f64>) -> [TimeColumn; 2] {
    [
        TimeColumn::new_duration_secs(EPISODE_TIMELINE, times_s.iter().copied()),
        TimeColumn::new_duration_secs(ALIGNED_TIMELINE, to_aligned(times_s)),
    ]
}

struct VideoRef {
    camera: String,
    recording_episode_id: String,
    recording_camera: String,
}

/// Log one episode's videos, signals and phases on its own time and on the aligned time.
fn log_episode(
    recording: &RecordingStream,
    store: &Store,
    connection: &Connection,
    episode_id: &str,
    label: &str,
    signals: &[String],
    to_aligned: &dyn Fn(&[f64]) -> Vec<f64>,
) -> Result<()> {
    let select: Vec<String> = signals
        .iter()
        .map(|signal| format!("CAST({} AS DOUBLE)", identifier(signal)))
        .collect();
    let mut statement = connection.prepare(&format!(
        "SELECT t_s, {} FROM canonical.main.frames WHERE _episode_id = ? ORDER BY frame_index",
        select.join(", ")
    ))?;
    let mut times: Vec<f64> = Vec::new();
    let mut values: Vec<Vec<f64>> = vec![Vec::new(); signals.len()];
    let mut rows = statement.query([episode_id])?;
    while let Some(row) = rows.next()? {
        times.push(row.get(0)?);
        for (index, column) in values.iter_mut().enumerate() {
            // A signal the episode does not have is a gap in the plot
            column.push(row.get::<_, Option<f64>>(index + 1)?.unwrap_or(f64::NAN));
        }
    }
    for (signal, column) in signals.iter().zip(values) {
        // Real and sim share signals/<signal>/, so one plot overlays both
        let entity = format!("signals/{signal}/{label}");
        recording.log_static(
            entity.as_str(),
            &SeriesLines::new()
                .with_colors([color(label)])
                .with_names([label])
                .with_widths([2.0]),
        )?;
        recording.send_columns(
            entity.as_str(),
            time_columns(&times, to_aligned),
            Scalars::new(column).columns_of_unit_batches()?,
        )?;
    }

    let phases = read_phases(connection, episode_id)?;
    if !phases.is_empty() {
        let starts: Vec<f64> = phases.iter().map(|phase| phase.t0_s).collect();
        recording.send_columns(
            format!("{label}/phases"),
            time_columns(&starts, to_aligned),
            TextLog::update_fields()
                .with_many_text(phases.iter().map(|phase| format!("{label} {}", phase.name)))
                .columns_of_unit_batches()?,
        )?;
    }

    let references: Vec<VideoRef> = connection
        .prepare(
            "SELECT camera, recording_episode_id, recording_camera \
            FROM canonical.main.video_refs WHERE _episode_id = ? ORDER BY camera",
        )?
        .query_map([episode_id], |row| {
            Ok(VideoRef {
                camera: row.get(0)?,
                recording_episode_id: row.get(1)?,
                recording_camera: row.get(2)?,
            })
        })?
        .collect::<Result<_, _>>()?;
    for reference in references {
        let context = || {
            format!(
                "video {} {} for {episode_id}",
                reference.recording_episode_id, reference.recording_camera
            )
        };
        let clips = store
            .recording_clips(&reference.recording_episode_id, &reference.recording_camera)
            .with_context(context)?;
        let frame_times_ns: Vec<i64> = clips
            .iter()
            .flat_map(|clip| clip.frame_times_ns.iter().copied())
            .collect();
        let bytes: Vec<Vec<u8>> = clips.into_iter().map(|clip| clip.bytes).collect();
        let asset = AssetVideo::from_file_contents(
            video::join(&bytes).with_context(context)?,
            Some(MediaType::mp4()),
        );
        let clip_ns = asset.read_frame_timestamps_nanos()?;
        if clip_ns.len() != frame_times_ns.len() {
            anyhow::bail!(
                "{}: the video has {} frames, video_frames lists {}",
                context(),
                clip_ns.len(),
                frame_times_ns.len()
            );
        }
        let entity = format!("{label}/cameras/{}", reference.camera);
        recording.log_static(entity.as_str(), &asset)?;
        let episode_s: Vec<f64> = frame_times_ns
            .iter()
            .map(|time_ns| *time_ns as f64 / 1e9)
            .collect();
        recording.send_columns(
            entity.as_str(),
            time_columns(&episode_s, to_aligned),
            VideoFrameReference::update_fields()
                .with_many_timestamp(clip_ns.into_iter().map(VideoTimestamp::from_nanos))
                .columns_of_unit_batches()?,
        )?;
    }
    Ok(())
}

/// Build a Rerun recording of one or two episodes, with the sim episode on the real clock.
fn build_recording(
    store: &Store,
    connection: &Connection,
    key: &str,
    episodes: &Episodes,
    signals: &[String],
    experiment: &Experiment,
) -> Result<Vec<u8>> {
    let (sim_breaks, real_breaks) = match (&episodes.real, &episodes.sim) {
        (Some(real), Some(sim)) => phase_breaks(
            &read_phases(connection, real)?,
            &read_phases(connection, sim)?,
        ),
        _ => (Vec::new(), Vec::new()),
    };
    let real_clock = |times: &[f64]| times.to_vec();
    let sim_clock = |times: &[f64]| align_times(times, &sim_breaks, &real_breaks);

    let (recording, storage) = rerun::RecordingStreamBuilder::new(APPLICATION_ID)
        .recording_id(key)
        .memory()?;
    layout(
        episodes,
        &signal_quantities(connection, &experiment.id, signals)?,
        &experiment.cameras,
    )
    .send(
        &recording,
        BlueprintActivation {
            make_active: true,
            make_default: true,
        },
    )?;
    for (label, episode_id) in episodes.labeled() {
        let to_aligned: &dyn Fn(&[f64]) -> Vec<f64> = if label == "sim" {
            &sim_clock
        } else {
            &real_clock
        };
        log_episode(
            &recording, store, connection, episode_id, label, signals, to_aligned,
        )?;
    }
    Ok(storage.drain_as_bytes()?)
}

/// The key of the recording of these episodes, building and caching it if needed.
pub fn ensure_recording(
    store: &Store,
    connection: &Connection,
    episodes: &Episodes,
    signals: &[String],
) -> Result<String> {
    let Some((_, first)) = episodes.labeled().first().copied() else {
        return not_found("No episode to show");
    };
    let experiment = episode_experiment(connection, first)?;
    let signals = if signals.is_empty() {
        experiment.comparison_signals.clone()
    } else {
        signals.to_vec()
    };
    if signals.is_empty() {
        return not_found(format!(
            "Experiment {} has no signals to show",
            experiment.id
        ));
    }
    let columns = column_names(connection, "canonical", "frames")?;
    if let Some(unknown) = signals.iter().find(|signal| !columns.contains(signal)) {
        return not_found(format!("Unknown signal {unknown}"));
    }
    let key = recording_key(connection, episodes, &signals)?;
    let path = recording_path(&key);
    if !store.exists(&path)? {
        let data = build_recording(store, connection, &key, episodes, &signals, &experiment)?;
        store.put(&path, data)?;
    }
    Ok(key)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_store::{CAR_ID, DRONE_ID, ToyStore, episode_id};

    fn phase(index: i64, name: &str, t0_s: f64, t1_s: f64) -> Phase {
        Phase {
            index,
            name: name.to_string(),
            t0_s,
            t1_s,
        }
    }

    #[test]
    fn phase_breaks_match_shared_phases_in_real_order() {
        let real = [phase(1, "reach", 1.0, 3.0), phase(0, "rest", 0.0, 1.0)];
        let sim = [
            phase(0, "rest", 0.0, 2.0),
            phase(1, "reach", 2.0, 6.0),
            phase(2, "grasp", 6.0, 7.0),
        ];
        assert_eq!(
            phase_breaks(&real, &sim),
            (vec![0.0, 2.0, 6.0], vec![0.0, 1.0, 3.0])
        );
    }

    #[test]
    fn align_times_stretches_inside_and_shifts_outside() {
        let aligned = align_times(&[0.0, 1.0, 2.0, 3.0, 5.0], &[1.0, 3.0], &[2.0, 3.0]);
        assert_eq!(aligned, vec![1.0, 2.0, 2.5, 3.0, 5.0]);
        assert_eq!(align_times(&[0.0, 1.0], &[], &[]), vec![0.0, 1.0]);
    }

    #[test]
    fn layout_builds_with_and_without_cameras() {
        let pair = Episodes {
            real: Some("x/real/a/ep_0001".to_string()),
            sim: Some("x/sim/b/ep_0002".to_string()),
        };
        let one = Episodes {
            real: Some("x/real/field/ep_0000".to_string()),
            sim: None,
        };
        let one_quantity = [("actuator".to_string(), vec!["gripper_open_pct".to_string()])];
        let two_quantities = [
            ("position".to_string(), vec!["altitude_m".to_string()]),
            ("actuator".to_string(), vec!["thrust_pct".to_string()]),
        ];
        for blueprint in [
            layout(&pair, &one_quantity, &["front".to_string()]),
            layout(&one, &two_quantities, &[]),
        ] {
            let (recording, storage) = rerun::RecordingStreamBuilder::new(APPLICATION_ID)
                .memory()
                .unwrap();
            blueprint
                .send(&recording, BlueprintActivation::default())
                .unwrap();
            assert!(!storage.drain_as_bytes().unwrap().is_empty());
        }
    }

    #[test]
    fn resolve_episodes_by_experiment_name_and_sim_alone() {
        let toy = ToyStore::new();
        let connection = toy.store.connect().unwrap();
        assert_eq!(
            resolve_episodes(&connection, "", "", "toy-drone").unwrap(),
            Episodes {
                real: Some(episode_id(DRONE_ID, "real", 0)),
                sim: Some(episode_id(DRONE_ID, "sim", 0)),
            }
        );
        let sim = episode_id(CAR_ID, "sim", 0);
        assert_eq!(
            resolve_episodes(&connection, "", &sim, "").unwrap(),
            Episodes {
                real: None,
                sim: Some(sim),
            }
        );
        let error = resolve_episodes(&connection, "", "", "nope").unwrap_err();
        assert!(error.to_string().contains("Unknown experiment"));
    }

    #[test]
    fn recording_key_depends_only_on_the_episodes_shown() {
        let toy = ToyStore::new();
        let connection = toy.store.connect().unwrap();
        let episodes = resolve_episodes(&connection, "", "", "toy-drone").unwrap();
        let signals = ["altitude_m".to_string()];
        let key = recording_key(&connection, &episodes, &signals).unwrap();
        // Rewriting every table, other experiments included, keeps the key
        toy.write_all(false);
        let connection = toy.store.connect().unwrap();
        assert_eq!(
            recording_key(&connection, &episodes, &signals).unwrap(),
            key
        );
        // Changing this episode's rows gives a new key
        toy.write_all(true);
        let connection = toy.store.connect().unwrap();
        assert_ne!(
            recording_key(&connection, &episodes, &signals).unwrap(),
            key
        );
    }
}
