import logging
from dataclasses import asdict
from pathlib import Path

import torch
from dataset.utils.create_movie_dataset import create_movie_dataset
from dataset.utils.create_next_movie_examples import create_next_movie_examples
from dataset.utils.download_movielens import download_movielens
from dataset.utils.load_movielens import load_movies, load_ratings
from evaluation.utils.evaluate_recommender import evaluate_recommender
from evaluation.utils.evaluate_retriever import evaluate_retriever
from ranking.utils.train_ranking_network import train_ranking_network
from recommender import Recommender
from retrieval.types.training_config import TrainingConfig
from retrieval.utils.get_device import get_device
from retrieval.utils.train_sequence_network import train_sequence_network

logger = logging.getLogger(__name__)

OUTPUT_DIRECTORY = Path("output")


def main(training_config: TrainingConfig) -> None:
    torch.manual_seed(42)
    movielens_directory = download_movielens(OUTPUT_DIRECTORY)
    dataset = create_movie_dataset(
        load_movies(movielens_directory / "movies.dat"),
        load_ratings(movielens_directory / "ratings.dat"),
    )
    validation_examples = create_next_movie_examples(dataset.validation_users)
    test_examples = create_next_movie_examples(dataset.test_users)
    logger.info(
        f"{len(dataset.movies)} movies, {len(dataset.training_users)} training users, "
        f"{len(dataset.validation_users)} validation users, {len(dataset.test_users)} test users",
    )

    recommender = Recommender(dataset.movies)
    recommender.popularity_retriever.fit(dataset.training_users)
    recommender.item_neighbor_retriever.fit(dataset.training_users)
    recommender.matrix_factorization_retriever.fit(dataset.training_users)
    device = get_device()
    logger.info(f"Training the sequence network on {device}")
    train_sequence_network(
        recommender.sequence_network,
        dataset.training_users,
        validation_examples,
        training_config,
        device,
    )
    # The retrievers know the training users too well, so the ranking learns from others
    train_ranking_network(
        recommender.ranking_network,
        recommender.create_candidates(
            [example.history for example in validation_examples],
        ),
        torch.tensor([example.next_movie for example in validation_examples]),
    )
    torch.save(
        {
            "movies": [asdict(movie) for movie in dataset.movies],
            "recommender": recommender.state_dict(),
        },
        OUTPUT_DIRECTORY / "recommender.pt",
    )

    for name, retriever in {
        "Popularity": recommender.popularity_retriever,
        "Item neighbors": recommender.item_neighbor_retriever,
        "Matrix factorization": recommender.matrix_factorization_retriever,
        "Sequence network": recommender.sequence_network,
    }.items():
        metrics = evaluate_retriever(retriever, test_examples)
        logger.info(
            f"{name}: HR@10 {metrics.hit_rate_at_10:.3f}, NDCG@10 {metrics.ndcg_at_10:.3f}, "
            f"HR@100 {metrics.hit_rate_at_100:.3f}",
        )
    for diversity in (0.0, 0.1, 0.3, 0.5):
        metrics, genre_count = evaluate_recommender(
            recommender,
            test_examples,
            diversity,
        )
        logger.info(
            f"Funnel with diversity {diversity}: HR@10 {metrics.hit_rate_at_10:.3f}, "
            f"NDCG@10 {metrics.ndcg_at_10:.3f}, {genre_count:.1f} genres per list",
        )


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main(TrainingConfig())
