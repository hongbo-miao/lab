import ast
import contextlib
import io

from robot.robot import Robot
from robot.simulator import EpisodeOverError

MAX_RESULT_CHARACTERS = 300
# Loops could run forever, and the rest could leave the session. This is not a sandbox
FORBIDDEN = (
    ast.While,
    ast.For,
    ast.comprehension,
    ast.Import,
    ast.ImportFrom,
    ast.FunctionDef,
    ast.AsyncFunctionDef,
    ast.Lambda,
    ast.ClassDef,
    ast.Pow,
    ast.LShift,
)


class PythonSession:
    """Runs the model's Python. Variables stay between answers."""

    def __init__(self, robot: Robot) -> None:
        self._variables = {
            "__builtins__": {"print": print, "round": round, "abs": abs},
            "robot": robot,
        }

    def run(self, code: str) -> str:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            try:
                tree = ast.parse(code)
                check_code(tree)
                exec(compile(tree, "<answer>", "exec"), self._variables)  # noqa: S102
            except EpisodeOverError:
                pass
            except Exception as error:  # noqa: BLE001 - the model reads its own errors
                print(f"{type(error).__name__}: {error}")  # noqa: T201
        return output.getvalue().strip()[:MAX_RESULT_CHARACTERS] or "ok"


def check_code(tree: ast.Module) -> None:
    for node in ast.walk(tree):
        is_private = isinstance(node, ast.Attribute) and node.attr.startswith("_")
        if isinstance(node, FORBIDDEN) or is_private:
            message = f"{type(node).__name__} is not allowed"
            raise SyntaxError(message)
