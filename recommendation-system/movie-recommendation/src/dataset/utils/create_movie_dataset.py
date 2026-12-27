from collections import defaultdict

import torch
from dataset.types.movie import Movie
from dataset.types.movie_dataset import MovieDataset
from dataset.types.rating import Rating

MINIMUM_LIKED_STARS = 4
MINIMUM_HISTORY_LENGTH = 5


def create_movie_dataset(
    movies: dict[int, Movie],
    ratings: list[Rating],
    training_share: float = 0.8,
    validation_share: float = 0.1,
) -> MovieDataset:
    """Train on the people who joined first and test on the people who joined last."""
    liked_ratings = [
        rating for rating in ratings if rating.stars >= MINIMUM_LIKED_STARS
    ]
    ratings_by_user = defaultdict(list)
    for rating in sorted(liked_ratings, key=lambda rating: rating.timestamp):
        ratings_by_user[rating.user_id].append(rating)
    # The ratings are sorted by time, so the users are sorted by when they joined
    users = list(ratings_by_user.values())
    validation_start = int(len(users) * training_share)
    test_start = int(len(users) * (training_share + validation_share))
    validation_timestamp = users[validation_start][0].timestamp
    test_timestamp = users[test_start][0].timestamp

    # Nothing may be learned from ratings that were made after the test began
    training_users = drop_later_ratings(users[:validation_start], validation_timestamp)
    validation_users = drop_later_ratings(
        users[validation_start:test_start],
        test_timestamp,
    )

    known_movie_ids = sorted(
        {rating.movie_id for user in training_users for rating in user},
    )
    index_by_movie_id = {
        movie_id: index for index, movie_id in enumerate(known_movie_ids)
    }
    return MovieDataset(
        movies=[movies[movie_id] for movie_id in known_movie_ids],
        training_users=create_histories(training_users, index_by_movie_id),
        validation_users=create_histories(validation_users, index_by_movie_id),
        test_users=create_histories(users[test_start:], index_by_movie_id),
    )


def drop_later_ratings(users: list[list[Rating]], timestamp: int) -> list[list[Rating]]:
    return [
        [rating for rating in user if rating.timestamp < timestamp] for user in users
    ]


def create_histories(
    users: list[list[Rating]],
    index_by_movie_id: dict[int, int],
) -> list[torch.Tensor]:
    histories = [
        [
            index_by_movie_id[rating.movie_id]
            for rating in user
            if rating.movie_id in index_by_movie_id
        ]
        for user in users
    ]
    return [
        torch.tensor(history)
        for history in histories
        if len(history) >= MINIMUM_HISTORY_LENGTH
    ]
