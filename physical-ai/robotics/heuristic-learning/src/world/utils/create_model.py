import mujoco
from world.types.conditions import Conditions

UPPER_ARM_LENGTH_M = 0.3
FINGER_RADIUS_M = 0.012
BOX_HEIGHT_M = 0.04
FOOT_RADIUS_M = 0.004
BOX_CENTER_HEIGHT_M = FOOT_RADIUS_M + BOX_HEIGHT_M / 2
PHYSICS_STEP_SECONDS = 0.005


def create_model(conditions: Conditions) -> mujoco.MjModel:
    """Describe a two-joint arm that pushes a box over a table with its finger."""
    half_length_m = conditions.box_length_m / 2
    half_width_m = conditions.box_width_m / 2
    half_height_m = BOX_HEIGHT_M / 2
    feet = "".join(
        f"""
            <geom type="sphere" size="{FOOT_RADIUS_M}" pos="{x} {y} {-half_height_m}"
                mass="0" priority="1" friction="{conditions.table_friction} 0 0"/>"""
        for x in (-0.7 * half_length_m, 0.7 * half_length_m)
        for y in (-0.7 * half_width_m, 0.7 * half_width_m)
    )
    return mujoco.MjModel.from_xml_string(f"""
<mujoco model="push_to_target">
    <option timestep="{PHYSICS_STEP_SECONDS}" integrator="implicitfast" cone="elliptic"/>
    <visual>
        <global offwidth="1280" offheight="960"/>
        <headlight ambient="0.4 0.4 0.4" diffuse="0.4 0.4 0.4"/>
    </visual>
    <asset>
        <texture type="skybox" builtin="flat" rgb1="0.94 0.95 0.96" width="8" height="8"/>
    </asset>
    <worldbody>
        <light pos="0.2 -0.4 2" dir="0 0.1 -1" diffuse="0.6 0.6 0.6"/>
        <camera name="overhead" pos="0.1 0 1.55" fovy="50"/>
        <geom name="table" type="box" size="0.8 0.8 0.05" pos="0 0 -0.05" rgba="0.86 0.84 0.8 1"/>
        <site name="target" type="box" size="{half_length_m} {half_width_m} 0.001" pos="0 0 0.001"
            rgba="0.1 0.68 0.48 1"/>
        <geom type="cylinder" size="0.04 0.05" pos="0 0 0.05" contype="0" conaffinity="0"
            rgba="0.2 0.2 0.22 1"/>
        <body name="upper_arm" pos="0 0 0.12">
            <joint name="shoulder" type="hinge" axis="0 0 1" armature="0.05"/>
            <geom type="capsule" fromto="0 0 0 {UPPER_ARM_LENGTH_M} 0 0" size="0.02" mass="1"
                contype="0" conaffinity="0" rgba="0.32 0.32 0.35 1"/>
            <body name="forearm" pos="{UPPER_ARM_LENGTH_M} 0 0">
                <joint name="elbow" type="hinge" axis="0 0 1" armature="0.05"
                    limited="true" range="5 155"/>
                <geom type="capsule" fromto="0 0 0 {conditions.forearm_length_m} 0 0" size="0.015"
                    mass="0.5" contype="0" conaffinity="0" rgba="0.45 0.45 0.48 1"/>
                <geom name="finger" type="cylinder" size="{FINGER_RADIUS_M} 0.05"
                    pos="{conditions.forearm_length_m} 0 -0.06" mass="0.05" friction="0.3 0 0"
                    rgba="0.92 0.41 0.2 1"/>
            </body>
        </body>
        <body name="box" pos="0 0 {BOX_CENTER_HEIGHT_M}">
            <freejoint/>
            <geom name="box" type="box" size="{half_length_m} {half_width_m} {half_height_m}"
                mass="{conditions.box_mass_kg}" friction="0.3 0 0" rgba="0.16 0.47 0.84 1"/>{feet}
        </body>
    </worldbody>
    <actuator>
        <velocity joint="shoulder" kv="5"/>
        <velocity joint="elbow" kv="5"/>
    </actuator>
</mujoco>
""")
