import torch
from retrieval.matrix_factorization_retriever import MatrixFactorizationRetriever


class TestMatrixFactorizationRetriever:
    def test_recommends_to_a_new_person_what_similar_people_like(self) -> None:
        torch.manual_seed(0)
        retriever = MatrixFactorizationRetriever(
            movie_count=6,
            dimension=2,
            regularization=0.1,
        )
        retriever.fit([torch.tensor([0, 1, 2])] * 5 + [torch.tensor([3, 4, 5])] * 5)

        scores = retriever.score_movies([torch.tensor([0, 1])])[0]

        assert scores[2] > scores[3:].max()
