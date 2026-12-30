# https://github.com/NVIDIA/physicsnemo/tree/main/examples/cfd/ldc_pinns

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import torch
from physicsnemo.distributed import DistributedManager
from physicsnemo.mesh import Mesh
from physicsnemo.mesh.primitives.planar import structured_grid
from physicsnemo.mesh.sampling import sample_random_points_on_cells
from physicsnemo.models.mlp.fully_connected import FullyConnected
from physicsnemo.sym.eq.pde import PDE
from physicsnemo.sym.eq.phy_informer import PhysicsInformer
from sympy import Function, Symbol
from torch.optim import Adam, lr_scheduler

logger = logging.getLogger(__name__)


class NavierStokes(PDE):
    # Steady, incompressible flow in 2D
    def __init__(self, nu: float, rho: float) -> None:
        self.dim = 2
        x, y = Symbol("x"), Symbol("y")
        u = Function("u")(x, y)
        v = Function("v")(x, y)
        p = Function("p")(x, y)
        self.equations = {
            "continuity": u.diff(x) + v.diff(y),
            "momentum_x": (
                u * u.diff(x)
                + v * u.diff(y)
                + p.diff(x) / rho
                - nu * (u.diff(x, 2) + u.diff(y, 2))
            ),
            "momentum_y": (
                u * v.diff(x)
                + v * v.diff(y)
                + p.diff(y) / rho
                - nu * (v.diff(x, 2) + v.diff(y, 2))
            ),
        }


def sample_points(mesh: Mesh, point_count: int) -> torch.Tensor:
    cell_indices = torch.randint(
        0,
        mesh.n_cells,
        (point_count,),
        device=mesh.points.device,
    )
    return sample_random_points_on_cells(mesh, cell_indices)


def main(step_count: int = 10000) -> None:
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)

    DistributedManager.initialize()  # Only call this once in the entire script!
    dist = DistributedManager()  # call if required elsewhere

    # make geometry
    height = 0.1
    width = 0.1
    interior_mesh = structured_grid.load(
        x_min=-width / 2,
        x_max=width / 2,
        y_min=-height / 2,
        y_max=height / 2,
        n_x=50,
        n_y=50,
        device=dist.device,
    )
    boundary_mesh = interior_mesh.get_boundary_mesh()

    model = FullyConnected(
        in_features=2,
        out_features=3,
        num_layers=6,
        layer_size=512,
    ).to(dist.device)

    phy_inf = PhysicsInformer(
        required_outputs=["continuity", "momentum_x", "momentum_y"],
        equations=NavierStokes(nu=0.01, rho=1.0),
        grad_method="autodiff",
        device=dist.device,
    )

    optimizer = Adam(model.parameters(), lr=1e-3)
    scheduler = lr_scheduler.LambdaLR(
        optimizer,
        lr_lambda=lambda step: 0.9999871767586216**step,
    )

    # inference geometry
    x = np.linspace(-width / 2, width / 2, 512)
    y = np.linspace(-height / 2, height / 2, 512)
    xx, yy = np.meshgrid(x, y, indexing="xy")
    inference_coords = torch.from_numpy(
        np.stack([xx.ravel(), yy.ravel()], axis=1),
    ).to(dist.device, torch.float)

    for i in range(step_count):
        optimizer.zero_grad()

        boundary_coords = sample_points(boundary_mesh, 2000)
        is_top_wall = boundary_coords[:, 1] >= height / 2 - 1e-7
        no_slip = boundary_coords[~is_top_wall]
        top_wall = boundary_coords[is_top_wall]

        # set requires_grad to true to enable gradient computation using autodiff
        coords = sample_points(interior_mesh, 4000).requires_grad_()
        # distance to the nearest wall
        sdf = torch.minimum(
            width / 2 - coords[:, 0:1].abs(),
            height / 2 - coords[:, 1:2].abs(),
        ).detach()

        # apply BC constraints
        no_slip_out = model(no_slip)
        top_wall_out = model(top_wall)
        interior_out = model(coords)

        u_no_slip = torch.mean(no_slip_out[:, 0:1] ** 2)
        v_no_slip = torch.mean(no_slip_out[:, 1:2] ** 2)
        u_slip = torch.mean(
            ((top_wall_out[:, 0:1] - 1.0) ** 2) * (1 - 20 * top_wall[:, 0:1].abs()),
        )  # weight the edges zero.
        v_slip = torch.mean(top_wall_out[:, 1:2] ** 2)

        # apply interior constraints
        phy_loss_dict = phy_inf.forward(
            {
                "coordinates": coords,
                "u": interior_out[:, 0:1],
                "v": interior_out[:, 1:2],
                "p": interior_out[:, 2:3],
            },
        )

        cont = phy_loss_dict["continuity"] * sdf
        mom_x = phy_loss_dict["momentum_x"] * sdf
        mom_y = phy_loss_dict["momentum_y"] * sdf

        phy_loss = (
            torch.mean(cont**2)
            + torch.mean(mom_x**2)
            + torch.mean(mom_y**2)
            + u_no_slip
            + v_no_slip
            + u_slip
            + v_slip
        )
        phy_loss.backward()
        optimizer.step()
        scheduler.step()

        if i % 1000 == 0:
            with torch.no_grad():
                inf_out = model(inference_coords)
            logger.info(
                f"Loss: {phy_loss.detach()}, LR: {optimizer.param_groups[0]['lr']}",
            )
            u, v, p = inf_out.cpu().numpy().T.reshape(3, 512, 512)
            fields = {"u": u, "v": v, "p": p, "u_mag": np.hypot(u, v)}

            fig, axes = plt.subplots(1, 4, figsize=(12, 4))
            for ax, (name, field) in zip(axes, fields.items(), strict=True):
                im = ax.imshow(field, origin="lower")
                fig.colorbar(im, ax=ax)
                ax.set_title(name)
            fig.savefig(output_dir / f"output_pc_{i}.png")
            plt.close(fig)


if __name__ == "__main__":
    main()
