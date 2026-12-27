import torch
from dataset.types.next_movie_example import NextMovieExample
from evaluation.types.recommendation_metrics import RecommendationMetrics
from evaluation.utils.calculate_metrics import calculate_metrics
from recommender import Recommender
from reranking.utils.diversify_movies import diversify_movies

BATCH_SIZE = 256


def evaluate_recommender(
    recommender: Recommender,
    examples: list[NextMovieExample],
    diversity: float,
) -> tuple[RecommendationMetrics, float]:
    """Measure the final lists, and how many different genres each one has."""
    recommendations = []
    for start in range(0, len(examples), BATCH_SIZE):
        histories = [
            example.history for example in examples[start : start + BATCH_SIZE]
        ]
        movies, scores = recommender.rank_movies(
            recommender.create_candidates(histories),
        )
        recommendations += [
            diversify_movies(
                movies[index],
                scores[index],
                recommender.sequence_network.movie_vectors,
                diversity=diversity,
            )
            for index in range(len(histories))
        ]
    recommended_movies = torch.stack(recommendations)
    next_movies = torch.tensor([example.next_movie for example in examples])
    genre_counts = (recommender.movie_genres[recommended_movies] > 0).any(1).sum(1)
    return (
        calculate_metrics(recommended_movies, next_movies),
        genre_counts.float().mean().item(),
    )
