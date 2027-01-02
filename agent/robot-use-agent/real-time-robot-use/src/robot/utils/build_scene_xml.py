import math

from robot.constants import (
    CUBE_COLORS,
    CUBE_HALF_SIZE_M,
    MAX_FINGER_OPENING_M,
    PHYSICS_STEP_S,
    PLATE_HALF_HEIGHT_M,
    PLATE_RADIUS_M,
)
from robot.types.scene import Scene

SCENE_XML = """
<mujoco model="tabletop">
    <compiler angle="radian"/>
    <option timestep="{timestep}" cone="elliptic" impratio="10" integrator="implicitfast"/>
    <visual>
        <global offwidth="640" offheight="480"/>
        <headlight ambient="0.35 0.35 0.35" diffuse="0.5 0.5 0.5"/>
    </visual>
    <worldbody>
        <light pos="0.8 0.3 1.6" dir="-0.2 -0.1 -1" diffuse="0.6 0.6 0.6"/>
        <camera name="front" pos="1.3 0 0.62" xyaxes="0 1 0 -0.676 0 0.737" fovy="45"/>
        <body name="table" pos="0.6 0 -0.02">
            <geom type="box" size="0.35 0.4 0.02" rgba="0.78 0.62 0.44 1" friction="1 0.005 0.0001"/>
        </body>
        <body name="hand" gravcomp="1">
            <joint name="hand_x" type="slide" axis="1 0 0" damping="200" range="0 1"/>
            <joint name="hand_y" type="slide" axis="0 1 0" damping="200" range="-0.6 0.6"/>
            <joint name="hand_z" type="slide" axis="0 0 1" damping="200" range="-0.05 0.8"/>
            <joint name="hand_yaw" type="hinge" axis="0 0 1" damping="3" armature="0.01" range="-3.3 3.3"/>
            <geom type="box" pos="0 0 0.062" size="0.022 0.055 0.012" rgba="0.92 0.92 0.94 1" mass="0.3"/>
            <geom type="cylinder" pos="0 0 0.13" size="0.03 0.056" rgba="0.92 0.92 0.94 1" mass="0.2"/>
            <body name="finger_left" gravcomp="1">
                <joint name="finger_left" type="slide" axis="0 1 0" range="0 {finger_max}" damping="4" armature="0.002"/>
                <geom type="box" pos="0 0.007 0.022" size="0.012 0.007 0.03" rgba="0.25 0.25 0.28 1"
                        friction="2 0.05 0.001" condim="4" mass="0.05"/>
            </body>
            <body name="finger_right" gravcomp="1">
                <joint name="finger_right" type="slide" axis="0 -1 0" range="0 {finger_max}" damping="4" armature="0.002"/>
                <geom type="box" pos="0 -0.007 0.022" size="0.012 0.007 0.03" rgba="0.25 0.25 0.28 1"
                        friction="2 0.05 0.001" condim="4" mass="0.05"/>
            </body>
        </body>
        <body name="plate" pos="{plate_x} {plate_y} {plate_half_height}">
            <geom type="cylinder" size="{plate_radius} {plate_half_height}" rgba="0.96 0.96 0.96 1"/>
        </body>
{cubes}
    </worldbody>
    <contact>
        <exclude body1="finger_left" body2="finger_right"/>
    </contact>
    <actuator>
        <position joint="hand_x" kp="3000" forcerange="-80 80"/>
        <position joint="hand_y" kp="3000" forcerange="-80 80"/>
        <position joint="hand_z" kp="3000" forcerange="-80 80"/>
        <position joint="hand_yaw" kp="30" forcerange="-5 5"/>
        <position joint="finger_left" kp="400" forcerange="-12 12"/>
        <position joint="finger_right" kp="400" forcerange="-12 12"/>
    </actuator>
</mujoco>
"""

CUBE_XML = """        <body name="{color} cube" pos="{x} {y} {half_size}" euler="0 0 {yaw}">
            <freejoint/>
            <geom type="box" size="{half_size} {half_size} {half_size}" rgba="{rgba}"
                    mass="0.05" friction="1.5 0.02 0.001" condim="4"/>
        </body>"""


def build_scene_xml(scene: Scene) -> str:
    cubes = "\n".join(
        CUBE_XML.format(
            color=cube.color,
            x=cube.x,
            y=cube.y,
            yaw=math.radians(cube.yaw),
            half_size=CUBE_HALF_SIZE_M,
            rgba=CUBE_COLORS[cube.color],
        )
        for cube in scene.cubes
    )
    return SCENE_XML.format(
        timestep=PHYSICS_STEP_S,
        finger_max=MAX_FINGER_OPENING_M,
        plate_x=scene.plate_x,
        plate_y=scene.plate_y,
        plate_radius=PLATE_RADIUS_M,
        plate_half_height=PLATE_HALF_HEIGHT_M,
        cubes=cubes,
    )
