from pathlib import Path

import gymnasium_robotics
import mujoco
import numpy as np
from simulation.types.towel_placement import TowelPlacement

ROBOT_PATH = (
    Path(gymnasium_robotics.__file__).parent / "envs/assets/fetch/pick_and_place.xml"
)
TABLE_CENTER_M = (1.3, 0.75)
TABLE_HEIGHT_M = 0.4
TOWEL_SIZE_M = 0.24
TOWEL_THICKNESS_M = 0.004
VERTICES_PER_SIDE = 11
FINGER_NAMES = ("robot0:l_gripper_finger_link", "robot0:r_gripper_finger_link")
POLICY_CAMERA = "policy"
VIDEO_CAMERA = "video"

SPACING_M = TOWEL_SIZE_M / (VERTICES_PER_SIDE - 1)
TOWEL_XML = f"""
<mujoco>
    <worldbody>
        <body name="towel">
            <flexcomp name="towel" type="grid" dim="2" mass="0.05" rgba="0.9 0.35 0.25 1"
                count="{VERTICES_PER_SIDE} {VERTICES_PER_SIDE} 1"
                spacing="{SPACING_M} {SPACING_M} {SPACING_M}"
                radius="{TOWEL_THICKNESS_M / 2}">
                <contact condim="4" friction="0.8 0.01 0.001" solref="0.008 1" selfcollide="auto"/>
                <elasticity young="1e4" poisson="0.2" thickness="0.003" elastic2d="both" damping="0.05"/>
            </flexcomp>
        </body>
    </worldbody>
</mujoco>
"""


def create_model(towel_placement: TowelPlacement) -> mujoco.MjModel:
    """Replace the block of the Fetch robot's pick and place scene with a towel."""
    spec = mujoco.MjSpec.from_file(str(ROBOT_PATH))
    spec.delete(spec.body("object0"))
    spec.delete(spec.body("floor0"))
    for marker in list(spec.body("robot0:mocap").geoms):
        spec.delete(marker)

    # Cloth is too stiff for the default integrator at this time step
    spec.option.integrator = mujoco.mjtIntegrator.mjINT_DISCRETE
    spec.option.timestep = 0.004
    spec.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    spec.option.impratio = 10
    spec.option.tolerance = 1e-6

    # At a yaw of 0, one corner points left and one points right
    yaw_rad = np.pi / 4 + towel_placement.yaw_rad
    frame = spec.worldbody.add_frame(
        pos=[
            TABLE_CENTER_M[0] + towel_placement.offset_x_m,
            TABLE_CENTER_M[1] + towel_placement.offset_y_m,
            TABLE_HEIGHT_M + TOWEL_THICKNESS_M / 2,
        ],
        quat=[np.cos(yaw_rad / 2), 0, 0, np.sin(yaw_rad / 2)],
    )
    towel_spec = mujoco.MjSpec.from_string(TOWEL_XML)
    frame.attach_body(towel_spec.body("towel"), "towel-", "")

    for geom in spec.body("table0").geoms:
        geom.friction = [0.8, 0.005, 0.0001]
    for finger_name in FINGER_NAMES:
        finger = spec.geom(finger_name)
        finger.friction = [2, 0.05, 0.01]
        finger.priority = 1
        # Like a soft mat, the table lets the fingertips reach under the towel
        spec.add_exclude(
            name=f"table-{finger_name}",
            bodyname1="table0",
            bodyname2=finger_name,
        )

    spec.worldbody.add_camera(
        name=POLICY_CAMERA,
        pos=[1.75, 0.75, 1.0],
        xyaxes=[0, 1, 0, -0.8, 0, 0.6],
        fovy=34,
    )
    spec.worldbody.add_camera(
        name=VIDEO_CAMERA,
        pos=[1.95, 0.3, 0.85],
        xyaxes=[0.57, 0.82, 0, -0.42, 0.29, 0.86],
        fovy=40,
    )
    for texture in spec.textures:
        if texture.type == mujoco.mjtTexture.mjTEXTURE_SKYBOX:
            texture.rgb1 = [0.75, 0.82, 0.9]
            texture.rgb2 = [0.95, 0.97, 1.0]
    return spec.compile()
