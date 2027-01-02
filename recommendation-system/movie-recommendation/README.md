# Movie Recommendation

## Core Idea

Name a few movies you like, and get ten more. It shows the funnel behind most large recommendation systems, such as video feeds, online shops and ads:

```mermaid
flowchart LR
    A[3,444 movies] --> B[Retrieval<br>Which 100 could fit?]
    B --> C[Ranking<br>Which fit best?]
    C --> D[Re-ranking<br>Is the list varied?]
    D --> E[10 movies]
```

Each step looks at fewer movies, so it can spend more time on each one. With only 3,444 movies, one step would be fast enough. With 100 million videos, the funnel is the only way to answer in milliseconds.

The ratings come from [MovieLens 1M](https://grouplens.org/datasets/movielens/1m/): one million ratings that 6,040 people gave in 2000 to 2003. It runs on macOS and Linux, and a GPU is optional.

```sh
just dev
```

`just dev` downloads the ratings, trains everything, compares the methods and saves the result in `output/recommender.pt`. Then ask for recommendations, with the latest movie last:

```sh
just recommend "Toy Story" "The Matrix"
just recommend --diversity=0.5 "Alien" "The Terminator"
```

```text
You like:
  The Matrix (1999) - Action, Sci-Fi, Thriller
  Toy Story (1995) - Animation, Children's, Comedy
You may like:
  Toy Story 2 (1999) - Animation, Children's, Comedy
  American Beauty (1999) - Comedy, Drama
  Forrest Gump (1994) - Comedy, Romance, War
  ...
```

## Results

Tested on 604 people the models have never seen, by guessing each of their last 10 liked movies among all 3,444. [Metrics](#metrics) explains the columns.

| Method | HR@10 | NDCG@10 | HR@100 |
| --- | --- | --- | --- |
| Popularity | 5.7% | 0.030 | 27% |
| Item neighbors | 8.5% | 0.044 | 35% |
| Matrix factorization | 11.4% | 0.056 | 49% |
| Sequence network | 25.9% | 0.139 | 67% |
| Sequence network + ranking | 28.1% | 0.152 | |

Re-ranking trades some of these hits for variety:

| Diversity | HR@10 | Different genres per list |
| --- | --- | --- |
| 0 | 28.1% | 7.5 |
| 0.1 (default) | 28.0% | 7.7 |
| 0.3 | 27.0% | 8.3 |
| 0.5 | 23.3% | 9.2 |

These numbers are from one run, which took 10 minutes on 4 CPU cores without a GPU.

### Why Is the Sequence Network So Much Better?

Because of the order. With each test history shuffled, its HR@10 falls from 25.9% to 8.9%, below matrix factorization. With everything shuffled except the last movie, it is still 20.4%, so knowing which movie came last gives most of the gain.

Part of this is probably not taste. People rated many movies in one sitting, from lists that the website showed them, so the order also holds traces of those lists. A high offline score can come from the way the data was collected, which is one reason why real systems trust A/B tests more.

## How It Works

### Data: Likes in Order

A rating of 4 or 5 stars counts as a like. Each person becomes a list of liked movies, oldest first. The task is always the same: given the first movies of a list, guess the next one.

The models learn from the 80% of people who joined first, and are tested on the 10% who joined last. No rating made after the test began is used for learning. A random split would let the models look into the future, which makes the scores look better than they are.

### 1. Retrieval: From All Movies to 100

Four methods, from simple to modern. Each one gives every movie a score:

- **Popularity**: how many people like the movie. Everyone gets the same list
- **Item neighbors**: two movies are similar if the same people like both. For movies $i$ and $j$, liked by $n_i$ and $n_j$ people, and by $n_{ij}$ people both:

  ```math
  \text{similarity}(i, j) = \frac{n_{ij}}{\sqrt{n_i n_j}}
  ```

- **Matrix factorization**: each person and each movie gets a vector of 64 numbers. The vectors are chosen so that the dot product of a person and a movie is high for a like. Nobody says what the numbers mean, but similar movies end up close together
- **Sequence network**: a small transformer ([SASRec](https://arxiv.org/abs/1808.09781)) reads the list of movies like a language model reads words, and predicts the next one. It is the only method that uses the order

The sequence network turns a person into one taste vector $t$, and each movie $i$ has a vector $v_i$. The score is their dot product $t \cdot v_i$. This matters at scale: the movie vectors can be computed in advance and put in a vector index, so finding the best 100 does not need to look at every movie. Systems built this way are called two-tower models.

### 2. Ranking: From 100 to an Order

Ranking looks at only 100 movies, so it can combine many clues about each one: the scores of all four methods, how well the genres match, the distance to the years of recent movies, and the similarity to the last movie. A small network weighs the clues, and learns to put the real next movie first:

```math
\text{loss} = -\log \frac{e^{s_{\text{next}}}}{\sum_{j=1}^{100} e^{s_j}}
```

It learns from people that the retrieval models have never seen. On their own training people, the retrieval scores are too good, and the ranking would trust them too much.

### 3. Re-Ranking: From the Best Movies to the Best List

Ten good movies are not always a good list, for example when all ten are Star Wars and Star Trek. Maximal Marginal Relevance picks the movies one by one. With relevance $r_i$, picked movies $P$ and diversity $d$, the next one has the highest

```math
(1 - d) \cdot r_i - d \cdot \max_{j \in P} \text{similarity}(i, j)
```

### Metrics

- **HR@10** (hit rate): how often the real next movie is among the ten recommended
- **NDCG@10**: the same, but a hit is worth 1 at the first place, 0.63 at the second and 0.29 at the tenth
- **HR@100**: how often retrieval keeps the real next movie. Ranking can never do better than this

### What It Leaves Out

- The data shows the order in which people rated movies on a website, which is often not the order in which they watched them
- People can only rate what they found, so popular movies get more ratings, and the models make them even more popular. Real systems fight this feedback loop
- Offline scores only show if a model guesses what people did anyway. Real systems compare versions with an A/B test on real users
- New movies without likes are never recommended. Real systems also learn from the text, images and video of an item
- Real ranking models predict several goals at once, such as clicks, watch time and purchases

### Things to Try

- Name the same movies in a different order. The last one changes the list the most
- Predict only from the last movie, by passing `history[-1:]`, and compare the scores
- Remove clues in `recommender.py` to see which ones the ranking needs

### Where to Start Reading

1. `src/recommender.py`: the whole funnel
2. `src/retrieval/item_neighbor_retriever.py`
3. `src/retrieval/matrix_factorization_retriever.py`
4. `src/retrieval/networks/sequence_network.py`
5. `src/ranking/utils/train_ranking_network.py`
6. `src/reranking/utils/diversify_movies.py`

## Data Source

F. Maxwell Harper and Joseph A. Konstan. 2015. The MovieLens Datasets: History and Context. ACM Transactions on Interactive Intelligent Systems 5, 4, Article 19. <https://doi.org/10.1145/2827872>
