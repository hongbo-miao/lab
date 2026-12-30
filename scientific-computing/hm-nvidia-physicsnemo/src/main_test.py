from pathlib import Path

import pytest
import torch
from main import NavierStokes, main
from physicsnemo.sym.eq.phy_informer import PhysicsInformer


class TestNavierStokes:
    def test_exact_solution_has_no_residual(self) -> None:
        nu = 0.01
        informer = PhysicsInformer(
            required_outputs=["continuity", "momentum_x", "momentum_y"],
            equations=NavierStokes(nu=nu, rho=1.0),
            grad_method="autodiff",
        )
        coords = torch.rand(16, 2, requires_grad=True)
        x, y = coords[:, 0:1], coords[:, 1:2] * 2 * torch.pi

        # Kovasznay flow
        k = 1 / (2 * nu) - (1 / (4 * nu**2) + 4 * torch.pi**2) ** 0.5
        decay = torch.exp(k * x)
        residuals = informer.forward(
            {
                "coordinates": coords,
                "u": 1 - decay * torch.cos(y),
                "v": k / (2 * torch.pi) * decay * torch.sin(y),
                "p": (1 - decay**2) / 2,
            },
        )

        for residual in residuals.values():
            assert torch.allclose(residual, torch.zeros_like(residual), atol=1e-4)


class TestMain:
    def test_first_step_saves_plot(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.chdir(tmp_path)

        main(step_count=1)

        assert (tmp_path / "output" / "output_pc_0.png").exists()
