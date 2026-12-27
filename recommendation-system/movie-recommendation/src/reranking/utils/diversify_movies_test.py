import torch
from reranking.utils.diversify_movies import diversify_movies


class TestDiversifyMovies:
    def test_prefers_a_different_movie_over_a_near_copy(self) -> None:
        movie_vectors = torch.tensor([[1.0, 0.0], [1.0, 0.01], [0.0, 1.0]])
        movies = torch.tensor([0, 1, 2])
        scores = torch.tensor([1.0, 0.9, 0.8])

        same_order = diversify_movies(
            movies,
            scores,
            movie_vectors,
            count=2,
            diversity=0,
        )
        diverse = diversify_movies(
            movies,
            scores,
            movie_vectors,
            count=2,
            diversity=0.5,
        )

        assert same_order.tolist() == [0, 1]
        assert diverse.tolist() == [0, 2]
