import logging
from pathlib import Path

import imageio_ffmpeg
from evaluation.utils.fold_towel import fold_towel
from policy.types.policy_kind import PolicyKind
from simulation.towel_simulation import COMMANDS_PER_SECOND, TowelSimulation
from simulation.utils.create_model import VIDEO_CAMERA

logger = logging.getLogger(__name__)

VIDEO_SIZE = (640, 480)


def record_fold(
    seed: int,
    kind: PolicyKind,
    policy_path: Path,
    video_path: Path,
) -> None:
    writer = imageio_ffmpeg.write_frames(
        str(video_path),
        VIDEO_SIZE,
        fps=COMMANDS_PER_SECOND,
    )
    writer.send(None)

    def write_frame(simulation: TowelSimulation) -> None:
        writer.send(simulation.render(VIDEO_CAMERA, *VIDEO_SIZE).tobytes())

    try:
        score = fold_towel(seed, kind, policy_path, on_step=write_frame)
    finally:
        writer.close()
    logger.info(
        f"Saved {video_path}: corner gap {score.corner_gap_m * 100:.1f} cm, "
        f"{'folded' if score.is_folded else 'not folded'}",
    )
