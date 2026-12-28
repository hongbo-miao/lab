import os
import runpy
import sys

from dextrah.training.simulation_runtime import SimulationRuntime

PLAY_SCRIPT = "scripts/rl/play.py"

original_launch = SimulationRuntime.launch


def read_position(name: str) -> tuple[float, ...]:
    return tuple(float(value) for value in os.environ[name].split(","))


def launch_with_video(self, cfg, args):  # noqa: ANN001, ANN201
    from dextrah.training.video.viewport_args import enable_viewport_capture  # noqa: PLC0415
    from dextrah.training.video.viewport_recorder import configure_viewport_capture  # noqa: PLC0415
    from isaaclab.envs import VideoRecorderCfg  # noqa: PLC0415

    cfg.viewer.resolution = (1280, 720)
    cfg.viewer.origin_type = "env"
    cfg.viewer.env_index = 0
    cfg.viewer.eye = read_position("CAMERA_POSITION")
    cfg.viewer.lookat = read_position("CAMERA_TARGET")
    configure_viewport_capture(cfg)
    enable_viewport_capture(args, cfg.sim)
    cfg.video_recorders = [
        VideoRecorderCfg(
            source="viz:kit",
            output_dir=os.environ["VIDEO_DIRECTORY"],
            video_length=int(os.environ["VIDEO_LENGTH"]),
        ),
    ]
    return original_launch(self, cfg, args)


# Dex has no recording option, so add one to its unchanged play script
SimulationRuntime.launch = launch_with_video
sys.argv[0] = PLAY_SCRIPT
runpy.run_path(PLAY_SCRIPT, run_name="__main__")
