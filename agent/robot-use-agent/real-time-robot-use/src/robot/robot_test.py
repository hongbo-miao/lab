import random

from robot.python_session import PythonSession
from robot.robot import Robot
from robot.simulator import Simulator
from robot.utils.create_scene import create_scene


def create_session() -> tuple[Simulator, PythonSession]:
    simulator = Simulator(create_scene(seed=0))
    return simulator, PythonSession(Robot(simulator, random.Random(0)))  # noqa: S311


class TestRobot:
    def test_measures_more_exactly_up_close(self) -> None:
        simulator = Simulator(create_scene(seed=0))
        robot = Robot(simulator, random.Random(0))  # noqa: S311
        cube = simulator.position("red cube")

        def measure_average_error() -> float:
            return sum(abs(robot.measure("red cube").x - cube[0]) for _ in range(50))

        far_error = measure_average_error()
        robot.goto(cube[0], cube[1], 0.12)
        assert measure_average_error() < far_error / 2

    def test_puts_the_cube_on_the_plate(self) -> None:
        simulator, session = create_session()
        session.run(
            f'cube = robot.measure("{simulator.goals[0].cube}")\n'
            "robot.goto(cube.x, cube.y, cube.top + 0.08, cube.yaw)\n"
            f'cube = robot.measure("{simulator.goals[0].cube}")\n'
            "robot.goto(cube.x, cube.y, cube.top - 0.02)",
        )
        assert session.run("print(robot.close())") == "True"
        assert not simulator.success
        session.run(
            'plate = robot.measure("plate")\n'
            "robot.goto(cube.x, cube.y, 0.15)\n"
            "robot.goto(plate.x, plate.y, 0.15)\n"
            "robot.goto(plate.x, plate.y, plate.top + 0.04)\n"
            "robot.open()",
        )
        assert simulator.success


class TestPythonSession:
    def test_keeps_variables_between_answers(self) -> None:
        _, session = create_session()
        assert session.run("height = 0.1") == "ok"
        assert session.run("print(height)") == "0.1"

    def test_gives_errors_back_to_the_model(self) -> None:
        _, session = create_session()
        assert session.run("print(cube)") == "NameError: name 'cube' is not defined"

    def test_refuses_code_that_could_run_forever(self) -> None:
        _, session = create_session()
        assert "not allowed" in session.run("while True:\n    pass")
        assert "not allowed" in session.run("import os")
        assert "not allowed" in session.run("robot._simulator.success = True")
