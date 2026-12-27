import torch
from ranking.networks.ranking_network import RankingNetwork
from ranking.types.candidates import Candidates
from torch.nn import functional


def train_ranking_network(
    network: RankingNetwork,
    candidates: Candidates,
    next_movies: torch.Tensor,
    epoch_count: int = 30,
    batch_size: int = 128,
) -> None:
    """Teach the network to put the real next movie above the other candidates."""
    is_next_movie = candidates.movies == next_movies[:, None]
    # Ranking cannot help when retrieval already lost the movie
    is_retrieved = is_next_movie.any(1)
    features = candidates.features[is_retrieved]
    targets = is_next_movie[is_retrieved].int().argmax(1)

    network.train()
    optimizer = torch.optim.AdamW(network.parameters(), lr=1e-3, weight_decay=0.01)
    for _ in range(epoch_count):
        for batch in torch.randperm(len(features)).split(batch_size):
            loss = functional.cross_entropy(network(features[batch]), targets[batch])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
    network.eval()
