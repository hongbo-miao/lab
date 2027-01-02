import pytest
import torch
from agent.conversation import Conversation
from agent.guesser import Guesser
from agent.play import write_answer_with_guesses, write_answers
from agent.types.options import Options
from transformers import DynamicCache, LlamaConfig, LlamaForCausalLM

END_TOKEN = 2
OPTIONS = Options(temperature=0, max_answer_tokens=20)


@pytest.fixture
def model() -> LlamaForCausalLM:
    torch.manual_seed(0)
    config = LlamaConfig(
        vocab_size=32,
        hidden_size=32,
        intermediate_size=64,
        num_hidden_layers=2,
        num_attention_heads=4,
        num_key_value_heads=2,
    )
    return LlamaForCausalLM(config).eval()


def write(model: LlamaForCausalLM, unread: list[list[int]]) -> list[list[int]]:
    answers, _ = write_answers(
        model,
        END_TOKEN,
        unread,
        DynamicCache(),
        None,
        OPTIONS,
    )
    return answers


class TestWriteAnswers:
    def test_answers_do_not_depend_on_the_other_conversations(
        self,
        model: LlamaForCausalLM,
    ) -> None:
        short, long = [5, 6, 7], [8, 9, 10, 11, 12, 13]
        together = write(model, [short, long])
        assert together == [*write(model, [short]), *write(model, [long])]


class TestWriteAnswerWithGuesses:
    @pytest.mark.parametrize("are_guesses_right", [True, False])
    def test_guesses_never_change_the_answer(
        self,
        model: LlamaForCausalLM,
        are_guesses_right: bool,
    ) -> None:
        conversation = [5, 6, 7, 8, 9, 10]
        (expected,) = write(model, [conversation])
        example = Conversation.__new__(Conversation)
        example.tokens = conversation + (
            expected if are_guesses_right else [3] * len(expected)
        )
        example.is_answer = [False] * 6 + [True] * len(expected)
        answer = write_answer_with_guesses(
            model,
            END_TOKEN,
            conversation,
            DynamicCache(),
            Guesser([example]),
            OPTIONS,
        )
        assert answer[:20] == expected[:20]
