from world.constants.scene import (
    LINK_LENGTH_M,
    PUCK_CENTER_HEIGHT_M,
    PUCK_HEIGHT_M,
    PUCK_RADIUS_M,
)
from world.types.physics import Physics

FOOT_RADIUS_M = 0.004
FOOT_DISTANCE_M = 0.018


def create_scene_xml(physics: Physics) -> str:
    """Describe the arm, the table and the puck. Both simulators read the same text."""
    # The puck stands on four small feet, because simulators disagree about large flat contacts
    foot_height_m = FOOT_RADIUS_M - PUCK_CENTER_HEIGHT_M
    feet = "".join(
        f"""
            <geom type="sphere" size="{FOOT_RADIUS_M}" pos="{x_m} {y_m} {foot_height_m}" mass="0"
                friction="{physics.friction} 0 0" priority="1" rgba="0.2 0.2 0.2 1"/>"""
        for x_m in (-FOOT_DISTANCE_M, FOOT_DISTANCE_M)
        for y_m in (-FOOT_DISTANCE_M, FOOT_DISTANCE_M)
    )
    return f"""
<mujoco model="push_to_target">
    <option timestep="0.002" integrator="implicitfast" cone="elliptic" impratio="10"/>
    <visual>
        <global offwidth="1280" offheight="960"/>
        <headlight ambient="0.35 0.35 0.35" diffuse="0.4 0.4 0.4"/>
        <quality shadowsize="4096"/>
    </visual>
    <asset>
        <texture type="skybox" builtin="flat" rgb1="0.85 0.87 0.9" width="8" height="8"/>
    </asset>
    <default>
        <default class="visual">
            <geom contype="0" conaffinity="0"/>
        </default>
    </default>
    <worldbody>
        <light pos="0.5 -1 2.5" dir="0.1 0.4 -1" diffuse="0.7 0.7 0.7"/>
        <camera name="overhead" pos="0.9 0 1.6" fovy="50"/>
        <camera name="front" pos="0.75 -1.1 1.15" xyaxes="1 0 0 0 0.72 0.69" fovy="50"/>
        <geom name="table" type="box" size="1.2 0.8 0.05" pos="0.9 0 -0.05"
            friction="{physics.friction} 0 0" rgba="0.55 0.42 0.3 1"/>
        <geom class="visual" type="cylinder" size="0.05 0.07" pos="0 0 0.07" rgba="0.2 0.2 0.22 1"/>
        <body name="upper_arm" pos="0 0 0.16">
            <joint name="shoulder" type="hinge" axis="0 0 1" armature="0.02"/>
            <geom class="visual" type="capsule" fromto="0 0 0 {LINK_LENGTH_M} 0 0" size="0.025"
                mass="1" rgba="0.95 0.95 0.95 1"/>
            <body name="forearm" pos="{LINK_LENGTH_M} 0 0">
                <joint name="elbow" type="hinge" axis="0 0 1" armature="0.02"/>
                <geom class="visual" type="capsule" fromto="0 0 0 {LINK_LENGTH_M} 0 0" size="0.02"
                    mass="0.6" rgba="0.95 0.95 0.95 1"/>
                <body name="hand" pos="{LINK_LENGTH_M} 0 0">
                    <joint name="wrist" type="hinge" axis="0 0 1" armature="0.005"/>
                    <geom class="visual" type="cylinder" size="0.008 0.065" pos="0 0 -0.07" mass="0.05"
                        rgba="0.2 0.2 0.22 1"/>
                    <geom type="box" size="0.03 0.004 0.01" pos="0.021 0.021 -0.142" euler="0 0 45"
                        mass="0.05" friction="0.2 0 0" rgba="0.9 0.9 0.92 1"/>
                    <geom type="box" size="0.03 0.004 0.01" pos="0.021 -0.021 -0.142" euler="0 0 -45"
                        mass="0.05" friction="0.2 0 0" rgba="0.9 0.9 0.92 1"/>
                </body>
            </body>
        </body>
        <body name="puck" pos="0 0 {PUCK_CENTER_HEIGHT_M}">
            <freejoint name="puck"/>
            <geom name="puck" type="cylinder" size="{PUCK_RADIUS_M} {PUCK_HEIGHT_M / 2}"
                mass="{physics.puck_mass_kg}" friction="0.2 0 0" rgba="0.05 0.25 0.9 1"/>{feet}
        </body>
    </worldbody>
    <actuator>
        <velocity joint="shoulder" kv="{physics.motor_gain}"/>
        <velocity joint="elbow" kv="{physics.motor_gain}"/>
        <velocity joint="wrist" kv="{physics.motor_gain / 10}"/>
    </actuator>
</mujoco>
"""
