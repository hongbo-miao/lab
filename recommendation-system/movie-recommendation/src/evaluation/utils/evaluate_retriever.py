import torch
from dataset.types.next_movie_example import NextMovieExample
from evaluation.types.recommendation_metrics import RecommendationMetrics
from evaluation.utils.calculate_metrics import calculate_metrics
from retrieval.types.retriever import Retriever
from retrieval.utils.retrieve_movies import retrieve_movies

BATCH_SIZE = 256


def evaluate_retriever(
    retriever: Retriever,
    examples: list[NextMovieExample],
) -> RecommendationMetrics:
    histories = [example.history for example in examples]
    recommendations = torch.cat(
        [
            retrieve_movies(retriever, histories[start : start + BATCH_SIZE])
            for start in range(0, len(histories), BATCH_SIZE)
        ],
    )
    next_movies = torch.tensor([example.next_movie for example in examples])
    return calculate_metrics(recommendations, next_movies)
