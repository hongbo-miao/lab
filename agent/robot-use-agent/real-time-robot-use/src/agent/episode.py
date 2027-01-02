import random

from agent.conversation import Conversation
from agent.prompt import get_system_prompt
from agent.types.style import Style
from robot.python_session import PythonSession
from robot.robot import Robot
from robot.simulator import Simulator
from robot.types.scene import Scene
from transformers import PreTrainedTokenizerBase

CODE_START = "```python\n"
CODE_END = "\n```"


class Episode:
    """One try at one task: a robot, a Python session and a conversation."""

    def __init__(
        self,
        tokenizer: PreTrainedTokenizerBase,
        scene: Scene,
        style: Style,
        seed: int,
    ) -> None:
        self.scene = scene
        self.simulator = Simulator(scene)
        self.robot = Robot(self.simulator, random.Random(seed))  # noqa: S311
        self.session = PythonSession(self.robot)
        self.conversation = Conversation(
            tokenizer,
            get_system_prompt(style),
            scene.instruction,
        )
        self.answers: list[str] = []
        self.results: list[str] = []
        self.decision_seconds: list[float] = []

    @property
    def success(self) -> bool:
        return self.simulator.success

    def act(self, answer: str) -> None:
        """Run the code in an answer, and add the robot's result to the conversation."""
        result = self.session.run(extract_code(answer))
        self.answers.append(answer)
        self.results.append(result)
        if not self.simulator.over:
            self.conversation.add_result(result)


def extract_code(answer: str) -> str:
    """Return the code after the thinking, or the whole answer if it has no thinking."""
    _, marker, code = answer.rpartition(CODE_START)
    return code.partition(CODE_END)[0] if marker else answer
