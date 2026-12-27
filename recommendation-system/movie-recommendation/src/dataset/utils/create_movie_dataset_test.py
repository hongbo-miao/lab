from dataset.types.movie import Movie
from dataset.types.rating import Rating
from dataset.utils.create_movie_dataset import create_movie_dataset


class TestCreateMovieDataset:
    def test_hides_the_future_from_training(self) -> None:
        movies = {
            movie_id: Movie(title=str(movie_id), year=1999, genres=("Drama",))
            for movie_id in range(20)
        }
        ratings = [
            Rating(user_id, movie_id, stars=5, timestamp=user_id * 100 + movie_id)
            for user_id in range(10)
            for movie_id in range(10)
        ]
        disliked_rating = Rating(user_id=0, movie_id=10, stars=1, timestamp=50)
        late_rating = Rating(user_id=0, movie_id=11, stars=5, timestamp=5000)

        dataset = create_movie_dataset(movies, [*ratings, disliked_rating, late_rating])

        assert len(dataset.training_users) == 8
        assert len(dataset.validation_users) == 1
        assert len(dataset.test_users) == 1
        assert dataset.training_users[0].tolist() == list(range(10))
