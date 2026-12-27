import re
from pathlib import Path

from dataset.types.movie import Movie
from dataset.types.rating import Rating


def load_movies(path: Path) -> dict[int, Movie]:
    movies = {}
    for line in path.read_text(encoding="latin-1").splitlines():
        movie_id, title_and_year, genres = line.split("::")
        movies[int(movie_id)] = parse_movie(title_and_year, genres)
    return movies


def parse_movie(title_and_year: str, genres: str) -> Movie:
    """Turn "Matrix, The (1999)" into the title "The Matrix" and the year 1999."""
    match = re.fullmatch(
        r"(.+?)(?:, (The|A|An))?((?: \(.+\))?) ?\((\d{4})\)",
        title_and_year,
    )
    if match is None:
        msg = f"Unexpected movie title: {title_and_year}"
        raise ValueError(msg)
    title, article, other_title, year = match.groups()
    return Movie(
        title=f"{article} {title}{other_title}" if article else f"{title}{other_title}",
        year=int(year),
        genres=tuple(genres.split("|")),
    )


def load_ratings(path: Path) -> list[Rating]:
    return [
        Rating(*map(int, line.split("::")))
        for line in path.read_text(encoding="latin-1").splitlines()
    ]
