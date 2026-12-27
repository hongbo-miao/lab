import argparse
import logging
from pathlib import Path

import torch
from dataset.types.movie import Movie
from recommender import Recommender

logger = logging.getLogger(__name__)

RECOMMENDER_PATH = Path("output/recommender.pt")


def main(titles: list[str], diversity: float) -> None:
    state = torch.load(RECOMMENDER_PATH, map_location="cpu", weights_only=True)
    movies = [Movie(**movie) for movie in state["movies"]]
    recommender = Recommender(movies)
    recommender.load_state_dict(state["recommender"])
    recommender.eval()

    history = [find_movie(movies, title) for title in titles]
    logger.info("You like:")
    for index in history:
        logger.info(f"  {describe_movie(movies[index])}")
    logger.info("You may like:")
    for index in recommender.recommend_movies(torch.tensor(history), diversity):
        logger.info(f"  {describe_movie(movies[index])}")


def find_movie(movies: list[Movie], title: str) -> int:
    """Find the movie with the shortest title that contains the given words."""
    matches = [
        index
        for index, movie in enumerate(movies)
        if title.lower() in movie.title.lower()
    ]
    if not matches:
        msg = f'No movie found for "{title}". The newest movies are from 2000'
        raise SystemExit(msg)
    return min(matches, key=lambda index: len(movies[index].title))


def describe_movie(movie: Movie) -> str:
    return f"{movie.title} ({movie.year}) - {', '.join(movie.genres)}"


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description="Recommend movies from ones you like")
    parser.add_argument(
        "titles",
        nargs="+",
        help="movies you like, the latest one last",
    )
    parser.add_argument("--diversity", type=float, default=0.1)
    arguments = parser.parse_args()
    main(arguments.titles, arguments.diversity)
