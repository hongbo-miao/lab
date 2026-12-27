import torch
from retrieval.networks.sequence_network import SequenceNetwork


class TestSequenceNetwork:
    def test_does_not_see_the_future(self) -> None:
        network = SequenceNetwork(movie_count=20).eval()

        taste_vectors = network(torch.tensor([[1, 2, 3, 4]]))
        other_taste_vectors = network(torch.tensor([[1, 2, 9, 8]]))

        torch.testing.assert_close(taste_vectors[:, :2], other_taste_vectors[:, :2])
        assert not torch.allclose(taste_vectors[:, 2:], other_taste_vectors[:, 2:])

    def test_padding_does_not_change_the_scores(self) -> None:
        network = SequenceNetwork(movie_count=20)
        history = torch.tensor([1, 2, 3])

        scores = network.score_movies([history])
        padded_scores = network.score_movies([history, torch.arange(10)])

        torch.testing.assert_close(scores[0], padded_scores[0])
