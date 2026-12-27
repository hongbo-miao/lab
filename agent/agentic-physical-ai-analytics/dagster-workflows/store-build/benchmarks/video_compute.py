"""
Measure the compute the two heavy ingest steps need, on this machine.

- encode: convert every LeRobot dataset folder into the Recording layer with the real converter,
    as ingest does, once per AV1 encoder. Reports wall time, CPU time, CPU-hours per camera-hour,
    output size and PSNR against the source frames.
- embed: embed the same frames with each onnxruntime provider there is, as phase embeddings do.
    Reports images per second and how close the vectors are.

Run from store-build with the dataset downloaded, e.g.
    PYTHONPATH=src uv run python benchmarks/video_compute.py encode --dataset=data --encoder=av1_nvenc
"""

import argparse
import io
import json
import multiprocessing
import os
import resource
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import av
import lance
import numpy as np
import onnxruntime
from converters.lerobot_v3 import LeRobotConverter, load_metadata
from huggingface_hub import snapshot_download
from pyarrow import fs
from recording_lance import RecordingLanceWriter
from video_embeddings import Embedder

REPOSITORY = "Maxwell-HSU/sim-real-cotrain-data"
REVISION = "29d6ac5a3b33a38ce0e759ab454f5b331cbf342d"
# Episodes per camera whose clips are compared with the source frames
PSNR_EPISODES = 3


def download(target: Path) -> list[Path]:
    """Download the experiment's LeRobot dataset folders, at the revision ingest pins."""
    snapshot_download(
        REPOSITORY,
        repo_type="dataset",
        revision=REVISION,
        allow_patterns=["real/*", "sim/*"],
        local_dir=target,
    )
    return sorted(path.parent.parent for path in target.glob("*/*/meta/info.json"))


def cpu_seconds() -> float:
    usage = [
        resource.getrusage(who)
        for who in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)
    ]
    return sum(item.ru_utime + item.ru_stime for item in usage)


def convert(task: tuple[str, str, str]) -> dict:
    """Convert one dataset folder into its own Recording folder; runs in a worker process."""
    folder, output, encoder = task
    os.environ["RECORDING_LANCE_VIDEO_ENCODER"] = encoder
    start_cpu, start = cpu_seconds(), time.perf_counter()
    LeRobotConverter(RecordingLanceWriter(output)).convert(
        folder,
        session_id=Path(folder).name,
    )
    return {"wall_s": time.perf_counter() - start, "cpu_s": cpu_seconds() - start_cpu}


def folder_size(path: Path) -> int:
    return sum(file.stat().st_size for file in path.rglob("*") if file.is_file())


def source_frames(folder: Path, camera: str, episode: dict) -> list[np.ndarray]:
    info = load_metadata(fs.LocalFileSystem(), str(folder)).info
    prefix = f"videos/{camera}"
    path = folder / info["video_path"].format(
        video_key=camera,
        chunk_index=episode[f"{prefix}/chunk_index"],
        file_index=episode[f"{prefix}/file_index"],
    )
    start_s, end_s = (
        episode[f"{prefix}/from_timestamp"],
        episode[f"{prefix}/to_timestamp"],
    )
    with av.open(str(path)) as container:
        return [
            frame.to_ndarray(format="rgb24")
            for frame in container.decode(video=0)
            if frame.time is not None and start_s - 1e-4 <= frame.time < end_s - 1e-4
        ]


def clip_frames(output: Path, episode_id: str, camera: str) -> list[np.ndarray]:
    segments = lance.dataset(output / "video_segments.lance")
    rows = segments.to_table(
        columns=["_segment_index"],
        filter=f"_episode_id = '{episode_id}' AND camera = '{camera}'",
        with_row_id=True,
    ).sort_by("_segment_index")
    frames: list[np.ndarray] = []
    for blob in segments.take_blobs("_clip", ids=rows["_rowid"].to_pylist()):
        with blob:
            clip = blob.read()
        with av.open(io.BytesIO(clip)) as container:
            frames.extend(
                frame.to_ndarray(format="rgb24") for frame in container.decode(video=0)
            )
    return frames


def psnr(folders: list[Path], outputs: list[Path]) -> float:
    """Mean PSNR of the clips' frames against the source frames, on a sample of episodes."""
    scores = []
    for folder, output in zip(folders[:2], outputs[:2], strict=True):
        metadata = load_metadata(fs.LocalFileSystem(), str(folder))
        cameras = metadata.keys_with_dtype({"video"})
        for episode in metadata.episodes[:PSNR_EPISODES]:
            episode_id = f"{folder.name}/{int(episode['episode_index']):06d}"
            for camera in cameras:
                source = source_frames(folder, camera, episode)
                encoded = clip_frames(output, episode_id, camera)
                for original, decoded in zip(source, encoded, strict=False):
                    error = np.mean(
                        (
                            original.astype(np.float64)
                            - decoded[: original.shape[0], : original.shape[1]]
                        )
                        ** 2,
                    )
                    scores.append(99.0 if error == 0 else 10 * np.log10(255**2 / error))
    return float(np.mean(scores))


def run_encode(arguments: argparse.Namespace) -> dict:
    folders = download(Path(arguments.dataset))[: arguments.folders]
    with tempfile.TemporaryDirectory(dir=arguments.work) as work:
        outputs = [Path(work) / f"{index:04d}" for index in range(len(folders))]
        tasks = [
            (str(folder), str(output), arguments.encoder)
            for folder, output in zip(folders, outputs, strict=True)
        ]
        start = time.perf_counter()
        with ProcessPoolExecutor(max_workers=arguments.workers) as pool:
            results = list(pool.map(convert, tasks))
        wall_s = time.perf_counter() - start
        video_s = 0.0
        for output in outputs:
            frames = lance.dataset(output / "video_frames.lance").count_rows()
            segments = lance.dataset(output / "video_segments.lance").to_table(
                columns=["_duration_ns"],
            )
            video_s += (
                float(np.sum(segments["_duration_ns"].to_numpy()) / 1e9)
                if frames
                else 0.0
            )
        cpu_s = sum(result["cpu_s"] for result in results)
        return {
            "step": "encode",
            "encoder": arguments.encoder,
            "workers": arguments.workers,
            "dataset_folders": len(folders),
            "camera_hours": round(video_s / 3600, 3),
            "wall_min": round(wall_s / 60, 2),
            "cpu_hours": round(cpu_s / 3600, 3),
            "cpu_hours_per_camera_hour": round(cpu_s / video_s, 3),
            "wall_min_per_camera_hour": round(wall_s / 60 / (video_s / 3600), 2),
            "output_mib": round(sum(folder_size(output) for output in outputs) / 2**20),
            "source_mib": round(
                sum(folder_size(folder / "videos") for folder in folders) / 2**20,
            ),
            "psnr_db": round(psnr(folders, outputs), 2),
        }


def sample_images(folders: list[Path], count: int) -> list[np.ndarray]:
    images: list[np.ndarray] = []
    for folder in folders:
        for path in sorted((folder / "videos").rglob("*.mp4")):
            with av.open(str(path)) as container:
                for index, frame in enumerate(container.decode(video=0)):
                    if index % 10 == 0:
                        images.append(frame.to_ndarray(format="rgb24"))
                    if len(images) >= count:
                        return images
    return images


def run_embed(arguments: argparse.Namespace) -> list[dict]:
    images = sample_images(download(Path(arguments.dataset)), arguments.images)
    results, vectors = [], {}
    for provider in ("CPUExecutionProvider", "CUDAExecutionProvider"):
        if provider not in onnxruntime.get_available_providers():
            continue
        embedder = Embedder(threads=os.cpu_count() or 1)
        embedder.session.set_providers([provider])
        embedder.embed(images[:32])  # warm up
        start = time.perf_counter()
        vectors[provider] = embedder.embed(images)
        seconds = time.perf_counter() - start
        results.append(
            {
                "step": "embed",
                "provider": provider,
                "images": len(images),
                "images_per_s": round(len(images) / seconds, 1),
            },
        )
    if len(vectors) == 2:
        cpu, gpu = vectors.values()
        results.append(
            {
                "step": "embed",
                "min_cosine_cpu_vs_gpu": round(
                    float(np.min(np.sum(cpu * gpu, axis=1))),
                    6,
                ),
            },
        )
    return results


# The embedder of each worker process, loaded once like a Ray worker's
_worker_embedder: Embedder | None = None


def start_worker(provider: str) -> None:
    global _worker_embedder  # noqa: PLW0603
    _worker_embedder = Embedder(threads=1)
    _worker_embedder.session.set_providers([provider])


def decode_and_embed(task: tuple[str, list[float]]) -> int:
    """Seek to the keyframe before each time, decode that frame and embed them all: one Ray task's work."""
    path, times = task
    images = []
    with av.open(path) as container:
        stream = container.streams.video[0]
        stream.codec_context.thread_type = "AUTO"
        for time_s in times:
            container.seek(round(time_s / stream.time_base), stream=stream)
            for frame in container.decode(stream):
                if frame.time is not None and frame.time >= time_s:
                    images.append(frame.to_ndarray(format="rgb24"))
                    break
    if _worker_embedder is None:
        msg = "start_worker did not run"
        raise RuntimeError(msg)
    _worker_embedder.embed(images)
    return len(images)


def run_embed_pipeline(arguments: argparse.Namespace) -> list[dict]:
    """Decode and embed frames of AV1 videos with a keyframe every second, in worker processes of one CPU each."""
    tasks = []
    for path in sorted(Path(arguments.videos).glob("*.mp4")):
        with av.open(str(path)) as container:
            duration_s = float(container.duration or 0) / av.time_base
        times = list(np.arange(0.5, duration_s - 0.5, arguments.every_s))
        # A few frames per task, as a phase-embedding task has per episode camera
        tasks.extend(
            (str(path), times[start : start + 5]) for start in range(0, len(times), 5)
        )
    results = []
    context = multiprocessing.get_context("spawn")
    for provider in ("CPUExecutionProvider", "CUDAExecutionProvider"):
        if provider not in onnxruntime.get_available_providers():
            continue
        with ProcessPoolExecutor(
            max_workers=arguments.workers,
            mp_context=context,
            initializer=start_worker,
            initargs=(provider,),
        ) as pool:
            list(pool.map(decode_and_embed, tasks[: arguments.workers]))  # warm up
            start = time.perf_counter()
            images = sum(pool.map(decode_and_embed, tasks))
            seconds = time.perf_counter() - start
        results.append(
            {
                "step": "embed-pipeline",
                "provider": provider,
                "workers": arguments.workers,
                "images": images,
                "images_per_s": round(images / seconds, 1),
            },
        )
    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("step", choices=["encode", "embed", "embed-pipeline"])
    parser.add_argument(
        "--dataset",
        default="data",
        help="Where to download the dataset",
    )
    parser.add_argument(
        "--work",
        default=None,
        help="Where to write the Recording folders",
    )
    parser.add_argument("--encoder", default="libsvtav1")
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    parser.add_argument("--images", type=int, default=2000)
    parser.add_argument("--videos", default="av1", help="AV1 videos for embed-pipeline")
    parser.add_argument(
        "--every-s",
        type=float,
        default=2.0,
        help="Seconds between embedded frames",
    )
    parser.add_argument(
        "--folders",
        type=int,
        default=None,
        help="Only the first N dataset folders, for a quick check",
    )
    arguments = parser.parse_args()
    steps = {
        "encode": run_encode,
        "embed": run_embed,
        "embed-pipeline": run_embed_pipeline,
    }
    results = steps[arguments.step](arguments)
    for result in results if isinstance(results, list) else [results]:
        print(json.dumps(result))  # noqa: T201


if __name__ == "__main__":
    main()
