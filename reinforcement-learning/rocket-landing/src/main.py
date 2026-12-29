import logging
from pathlib import Path

from evaluation.utils.evaluate_agent import evaluate_agent
from training.types.training_config import TrainingConfig
from training.utils.save_policy import save_policy
from training.utils.train_agent import train_agent

logger = logging.getLogger(__name__)

OUTPUT_DIRECTORY = Path("output")
EVALUATION_EPISODE_COUNT = 200
EVALUATION_SEED = 1000


def main() -> None:
    OUTPUT_DIRECTORY.mkdir(exist_ok=True)
    agent = train_agent(TrainingConfig())
    save_policy(agent, OUTPUT_DIRECTORY / "agent.json")
    landing_rate = evaluate_agent(agent, EVALUATION_EPISODE_COUNT, EVALUATION_SEED)
    logger.info(f"Landed {landing_rate:.1%} of {EVALUATION_EPISODE_COUNT} new flights")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main()
