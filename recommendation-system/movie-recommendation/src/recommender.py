import torch
from dataset.types.movie import Movie
from dataset.utils.create_history_matrix import create_history_matrix
from ranking.networks.ranking_network import RankingNetwork
from ranking.types.candidates import Candidates
from reranking.utils.diversify_movies import diversify_movies
from retrieval.item_neighbor_retriever import ItemNeighborRetriever
from retrieval.matrix_factorization_retriever import MatrixFactorizationRetriever
from retrieval.networks.sequence_network import SequenceNetwork
from retrieval.popularity_retriever import PopularityRetriever
from retrieval.utils.retrieve_movies import retrieve_movies
from torch import nn
from torch.nn import functional

RECENT_MOVIE_COUNT = 5
FEATURE_COUNT = 8


class Recommender(nn.Module):
    """The whole funnel: retrieve 100 movies, rank them, then pick 10 different ones."""

    def __init__(self, movies: list[Movie]) -> None:
        super().__init__()
        self.popularity_retriever = PopularityRetriever(len(movies))
        self.item_neighbor_retriever = ItemNeighborRetriever(len(movies))
        self.matrix_factorization_retriever = MatrixFactorizationRetriever(len(movies))
        self.sequence_network = SequenceNetwork(len(movies))
        self.ranking_network = RankingNetwork(FEATURE_COUNT)

        genres = sorted({genre for movie in movies for genre in movie.genres})
        self.movie_genres = functional.normalize(
            torch.tensor(
                [
                    [float(genre in movie.genres) for genre in genres]
                    for movie in movies
                ],
            ),
        )
        self.movie_years = torch.tensor([float(movie.year) for movie in movies])

    @torch.inference_mode()
    def create_candidates(self, histories: list[torch.Tensor]) -> Candidates:
        """Retrieve movies and collect clues that are too slow to compute for every movie."""
        movies = retrieve_movies(self.sequence_network, histories)
        recent_histories = [history[-RECENT_MOVIE_COUNT:] for history in histories]
        last_movies = torch.stack([history[-1] for history in histories])
        recent_years = torch.stack(
            [self.movie_years[history].mean() for history in recent_histories],
        )
        features = torch.stack(
            [
                scores.gather(1, movies)
                for scores in (
                    self.sequence_network.score_movies(histories),
                    self.matrix_factorization_retriever.score_movies(histories),
                    self.item_neighbor_retriever.score_movies(histories),
                    self.popularity_retriever.score_movies(histories),
                    self.item_neighbor_retriever.similarities[last_movies],
                    self.score_genres(histories),
                    self.score_genres(recent_histories),
                    -(self.movie_years - recent_years[:, None]).abs(),
                )
            ],
            dim=-1,
        )
        # Only the differences between the candidates of the same person matter
        features = (features - features.mean(1, keepdim=True)) / (
            features.std(1, keepdim=True) + 1e-6
        )
        return Candidates(movies=movies, features=features)

    def score_genres(self, histories: list[torch.Tensor]) -> torch.Tensor:
        likes = create_history_matrix(histories, len(self.movie_genres))
        return functional.normalize(likes @ self.movie_genres) @ self.movie_genres.T

    @torch.inference_mode()
    def rank_movies(self, candidates: Candidates) -> tuple[torch.Tensor, torch.Tensor]:
        """Sort the candidates of each person from best to worst."""
        scores, order = self.ranking_network(candidates.features).sort(descending=True)
        return candidates.movies.gather(1, order), scores

    def recommend_movies(self, history: torch.Tensor, diversity: float) -> torch.Tensor:
        movies, scores = self.rank_movies(self.create_candidates([history]))
        return diversify_movies(
            movies[0],
            scores[0],
            self.sequence_network.movie_vectors,
            diversity=diversity,
        )
