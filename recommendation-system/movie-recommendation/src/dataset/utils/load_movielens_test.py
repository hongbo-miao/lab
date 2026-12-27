import pytest
from dataset.types.movie import Movie
from dataset.utils.load_movielens import parse_movie


class TestParseMovie:
    @pytest.mark.parametrize(
        ("title_and_year", "expected_title"),
        [
            ("Toy Story (1995)", "Toy Story"),
            ("Matrix, The (1999)", "The Matrix"),
            ("Postino, Il (The Postman) (1994)", "Postino, Il (The Postman)"),
            (
                "Shall We Dance? (Shall We Dansu?) (1996)",
                "Shall We Dance? (Shall We Dansu?)",
            ),
        ],
    )
    def test_moves_the_article_to_the_front(
        self,
        title_and_year: str,
        expected_title: str,
    ) -> None:
        movie = parse_movie(title_and_year, "Comedy|Drama")

        assert movie == Movie(
            expected_title,
            int(title_and_year[-5:-1]),
            ("Comedy", "Drama"),
        )
