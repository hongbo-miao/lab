from itertools import product
from pathlib import Path

from pxr import Gf, Usd, UsdGeom, UsdPhysics
from world.constants.scene import (
    ARM_HEIGHT_M,
    FOOT_DISTANCE_M,
    FOOT_HEIGHT_M,
    FOOT_RADIUS_M,
    LINK_LENGTH_M,
    LINK_MASSES_KG,
    PUCK_HEIGHT_M,
    PUCK_RADIUS_M,
)

CUE_CORNER_M = 0.021
CUE_HEIGHT_M = -0.142
HAND_LENGTH_M = 0.05


def create_robot_usd(path: Path) -> None:
    """Describe the same arm as in the MuJoCo scene, in the file format of Isaac."""
    stage = create_stage(path, "/Robot")
    UsdPhysics.ArticulationRootAPI.Apply(stage.GetPrimAtPath("/Robot"))
    previous = add_body(stage, "/Robot/base", (0, 0, ARM_HEIGHT_M), 1, 0.1)
    anchor = UsdPhysics.FixedJoint.Define(stage, "/Robot/anchor")
    anchor.CreateBody1Rel().SetTargets([previous.GetPath()])
    anchor.CreateLocalPos0Attr(Gf.Vec3f(0, 0, ARM_HEIGHT_M))

    names = ("shoulder", "elbow", "wrist")
    links = ("upper_arm", "forearm", "hand")
    for index, (name, link, mass_kg) in enumerate(
        zip(names, links, LINK_MASSES_KG, strict=True),
    ):
        body = add_body(
            stage,
            f"/Robot/{link}",
            (index * LINK_LENGTH_M, 0, ARM_HEIGHT_M),
            mass_kg,
            HAND_LENGTH_M if link == "hand" else LINK_LENGTH_M,
        )
        joint = UsdPhysics.RevoluteJoint.Define(stage, f"/Robot/{name}")
        joint.CreateBody0Rel().SetTargets([previous.GetPath()])
        joint.CreateBody1Rel().SetTargets([body.GetPath()])
        joint.CreateAxisAttr("Z")
        joint.CreateLocalPos0Attr(Gf.Vec3f(LINK_LENGTH_M if index > 0 else 0, 0, 0))
        joint.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
        UsdPhysics.DriveAPI.Apply(joint.GetPrim(), "angular").CreateTypeAttr("force")
        if link != "hand":
            arm = UsdGeom.Capsule.Define(stage, f"/Robot/{link}/shape")
            arm.CreateAxisAttr("X")
            arm.CreateRadiusAttr(0.02)
            arm.CreateHeightAttr(LINK_LENGTH_M)
            arm.AddTranslateOp().Set(Gf.Vec3d(LINK_LENGTH_M / 2, 0, 0))
            arm.CreateDisplayColorAttr([Gf.Vec3f(0.95, 0.95, 0.95)])
        previous = body

    for name, side in (("left", 1), ("right", -1)):
        cue = UsdGeom.Cube.Define(stage, f"/Robot/hand/cue_{name}")
        cue.CreateSizeAttr(1)
        cue.AddTranslateOp().Set(
            Gf.Vec3d(CUE_CORNER_M, side * CUE_CORNER_M, CUE_HEIGHT_M),
        )
        cue.AddRotateZOp().Set(side * 45)
        cue.AddScaleOp().Set(Gf.Vec3f(0.06, 0.008, 0.02))
        UsdPhysics.CollisionAPI.Apply(cue.GetPrim())
    stage.Save()


def create_puck_usd(path: Path) -> None:
    stage = create_stage(path, "/Puck")
    root = stage.GetPrimAtPath("/Puck")
    UsdPhysics.RigidBodyAPI.Apply(root)
    UsdPhysics.MassAPI.Apply(root).CreateMassAttr(0.15)
    puck = UsdGeom.Cylinder.Define(stage, "/Puck/shape")
    puck.CreateRadiusAttr(PUCK_RADIUS_M)
    puck.CreateHeightAttr(PUCK_HEIGHT_M)
    puck.CreateDisplayColorAttr([Gf.Vec3f(0.05, 0.25, 0.9)])
    UsdPhysics.CollisionAPI.Apply(puck.GetPrim())
    for index, (x_m, y_m) in enumerate(
        product((-FOOT_DISTANCE_M, FOOT_DISTANCE_M), repeat=2),
    ):
        foot = UsdGeom.Sphere.Define(stage, f"/Puck/foot_{index}")
        foot.CreateRadiusAttr(FOOT_RADIUS_M)
        foot.AddTranslateOp().Set(Gf.Vec3d(x_m, y_m, FOOT_HEIGHT_M))
        UsdPhysics.CollisionAPI.Apply(foot.GetPrim())
    stage.Save()


def create_stage(path: Path, root: str) -> Usd.Stage:
    path.unlink(missing_ok=True)
    stage = Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1)
    stage.SetDefaultPrim(UsdGeom.Xform.Define(stage, root).GetPrim())
    return stage


def add_body(
    stage: Usd.Stage,
    path: str,
    position_m: tuple[float, float, float],
    mass_kg: float,
    length_m: float,
) -> Usd.Prim:
    body = UsdGeom.Xform.Define(stage, path)
    body.AddTranslateOp().Set(Gf.Vec3d(*position_m))
    UsdPhysics.RigidBodyAPI.Apply(body.GetPrim())
    mass = UsdPhysics.MassAPI.Apply(body.GetPrim())
    mass.CreateMassAttr(mass_kg)
    # Like a rod that starts at the joint
    inertia = mass_kg * length_m**2 / 12
    mass.CreateDiagonalInertiaAttr(Gf.Vec3f(inertia, inertia, inertia))
    mass.CreateCenterOfMassAttr(Gf.Vec3f(length_m / 2, 0, 0))
    return body.GetPrim()
