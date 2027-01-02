import main
import pytest
import torch
from model.gnn import GNN
from torch_geometric.data import Batch, Data


class TestTrain:
    @pytest.mark.parametrize("gnn_type", ["gin", "gcn"])
    def test_trains_on_molecules(self, gnn_type: str) -> None:
        molecule = Data(
            x=torch.zeros(3, 9, dtype=torch.long),
            edge_index=torch.tensor([[0, 1, 1, 2], [1, 0, 2, 1]]),
            edge_attr=torch.zeros(4, 3, dtype=torch.long),
            y=torch.tensor([[1]]),
        )
        batch = Batch.from_data_list([molecule, molecule])
        model = GNN(num_tasks=1, num_layer=2, emb_dim=8, gnn_type=gnn_type)
        optimizer = torch.optim.Adam(model.parameters())

        weights = [parameter.clone() for parameter in model.parameters()]

        loss = main.train(model, "cpu", [batch], optimizer, "binary classification")

        assert loss > 0
        assert any(
            not torch.equal(before, after)
            for before, after in zip(weights, model.parameters(), strict=True)
        )
        assert model(batch).shape == (2, 1)


class TestGetBestEpochIndex:
    @pytest.mark.parametrize(
        ("task_type", "expected_index"),
        [("binary classification", 1), ("regression", 2)],
    )
    def test_follows_metric_direction(
        self,
        task_type: str,
        expected_index: int,
    ) -> None:
        assert main.get_best_epoch_index([0.7, 0.9, 0.5], task_type) == expected_index
