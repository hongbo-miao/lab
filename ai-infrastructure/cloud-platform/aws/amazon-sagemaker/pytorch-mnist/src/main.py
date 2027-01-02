import logging

from utils.get_args import get_args
from utils.train import train

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    train(get_args())
