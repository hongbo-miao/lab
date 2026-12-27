from dataclasses import dataclass


@dataclass(frozen=True)
class Rating:
    user_id: int
    movie_id: int
    stars: int
    timestamp: int
