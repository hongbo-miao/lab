import mujoco
import numpy as np
from world.constants.scene import PUCK_CENTER_HEIGHT_M, TARGET_RADIUS_M
from world.types.physics import Physics
from world.types.world import World
from world.utils.create_scene_xml import create_scene_xml


class WorldRenderer:
    """Draws both worlds with MuJoCo, so that they look the same."""

    def __init__(self, width: int, height: int) -> None:
        self.model = mujoco.MjModel.from_xml_string(
            create_scene_xml(Physics(friction=0)),
        )
        self.data = mujoco.MjData(self.model)
        self.renderer = mujoco.Renderer(self.model, height, width)

    def render(
        self,
        world: World,
        index: int,
        camera: str,
        target: np.ndarray | None = None,
    ) -> np.ndarray:
        self.data.qpos[:3] = world.joint_positions[index]
        self.data.qpos[3:6] = [*world.puck_positions[index], PUCK_CENTER_HEIGHT_M]
        mujoco.mj_forward(self.model, self.data)
        self.renderer.update_scene(self.data, camera)
        if target is not None:
            for radius_m, height_m, color in [
                (TARGET_RADIUS_M, 0.0005, (0.9, 0.15, 0.1, 1)),
                (TARGET_RADIUS_M / 2, 0.001, (1, 1, 1, 1)),
            ]:
                scene = self.renderer.scene
                mujoco.mjv_initGeom(
                    scene.geoms[scene.ngeom],
                    mujoco.mjtGeom.mjGEOM_CYLINDER,
                    np.array([radius_m, height_m, 0]),
                    np.array([*target, 0.0]),
                    np.eye(3).flatten(),
                    np.array(color, dtype=np.float32),
                )
                scene.ngeom += 1
        return self.renderer.render()

    def close(self) -> None:
        self.renderer.close()
