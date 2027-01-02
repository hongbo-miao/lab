"""The expert that the model copies. Like a person, it is good but not perfect."""

import random
from collections.abc import Iterator

from agent.episode import CODE_END, CODE_START, Episode
from agent.types.style import Style
from robot.types.measurement import Measurement, Sighting

# The expert often skips the second look, and is then lucky or not
LOOK_TWICE_CHANCE = 0.15
GRASP_DEPTHS_M = (0.015, 0.02, 0.025)


def solve(episode: Episode, style: Style, rng: random.Random) -> None:
    """Try the task once, one answer at a time."""
    writers = {
        Style.SHORT: write_short_answers,
        Style.ONE_MOVE: write_one_move_answers,
        Style.LONG_THINKING: write_long_thinking_answers,
        Style.OWN_MATH: write_own_math_answers,
    }
    if style.has_many_tasks:
        answers = write_goal_answers(episode, rng, style == Style.NOTES)
    else:
        look_twice = rng.random() < LOOK_TWICE_CHANCE
        answers = writers[style](episode, look_twice, rng.choice(GRASP_DEPTHS_M))
    for answer in answers:
        episode.conversation.add_answer_text(answer)
        episode.act(answer)
        if episode.simulator.over:
            break


def write_short_answers(
    episode: Episode,
    look_twice: bool,
    depth: float,
) -> Iterator[str]:
    cube = f'robot.measure("{episode.scene.goals[0].cube}")'
    yield f'cube = {cube}\nplate = robot.measure("plate")\nprint(cube)\nprint(plate)'
    second_look = f"cube = {cube}\n" if look_twice else ""
    yield (
        "robot.goto(cube.x, cube.y, cube.top + 0.08, cube.yaw)\n"
        f"{second_look}"
        f"robot.goto(cube.x, cube.y, cube.top - {depth})\n"
        "print(robot.close())"
    )
    yield (
        "robot.goto(cube.x, cube.y, 0.15)\n"
        "robot.goto(plate.x, plate.y, 0.15)\n"
        "robot.goto(plate.x, plate.y, plate.top + 0.04)\n"
        "robot.open()\n"
        "robot.goto(plate.x, plate.y, 0.15)"
    )


def write_goal_answers(
    episode: Episode,
    rng: random.Random,
    has_notes: bool,
) -> Iterator[str]:
    """Move one cube after the other. Notes say only what the code does not."""

    def note(text: str) -> str:
        return f"# {text}\n" if has_notes else ""

    goals = episode.scene.goals
    for index, goal in enumerate(goals):
        cube, place = (
            f'{variable} = robot.measure("{name}")\n'
            for variable, name in (("cube", goal.cube), ("place", goal.place))
        )
        next_goals = [f"{goal.cube} on {goal.place}" for goal in goals[index + 1 :]]
        yield (
            f"{note(f'now: {goal.cube} on {goal.place}')}"
            f"{note(f'later: {", ".join(next_goals) or "nothing"}')}"
            f"{cube}{place}print(cube)\nprint(place)"
        )
        second_look = cube if rng.random() < LOOK_TWICE_CHANCE else ""
        yield (
            f"{note(f'fetch the {goal.cube}')}"
            "robot.goto(cube.x, cube.y, cube.top + 0.08, cube.yaw)\n"
            f"{second_look}"
            f"robot.goto(cube.x, cube.y, cube.top - {rng.choice(GRASP_DEPTHS_M)})\n"
            "print(robot.close())"
        )
        second_look = place if rng.random() < LOOK_TWICE_CHANCE else ""
        yield (
            f"{note(f'bring the {goal.cube} to the {goal.place}')}"
            "robot.goto(cube.x, cube.y, 0.24)\n"
            "robot.goto(place.x, place.y, 0.24)\n"
            "robot.goto(place.x, place.y, place.top + 0.08)\n"
            f"{second_look}"
            "robot.goto(place.x, place.y, place.top + 0.03)\n"
            "robot.open()\n"
            "robot.goto(place.x, place.y, 0.24)"
        )


def write_one_move_answers(
    episode: Episode,
    look_twice: bool,
    depth: float,
) -> Iterator[str]:
    """Make the same moves, with one answer for each."""
    for answer in write_short_answers(episode, look_twice, depth):
        if answer.startswith("cube = "):
            yield answer
        else:
            yield from answer.split("\n")


def write_long_thinking_answers(
    episode: Episode,
    look_twice: bool,
    depth: float,
) -> Iterator[str]:
    """Write the same code, after explaining every step in words."""
    cube = episode.scene.goals[0].cube
    thoughts = (
        lambda: (
            f"The task is to {episode.scene.instruction}. First I need to know where things are. "
            f"There are three cubes on the table, and only the {cube} matters. "
            f"I also need the plate, because that is where the {cube} has to go. "
            "I will measure both, keep them in variables, and print them so that I can check the numbers "
            "before I move the hand."
        ),
        lambda: (
            f"The robot says {episode.results[0].replace(chr(10), ' and ')}. Both are on the table and in reach. "
            "Going straight to the cube could push it away, so I first move to 8 cm above it, and turn the hand "
            "to the yaw of the cube so that the fingers are parallel to its sides. "
            + (
                "Measuring is more exact up close, so I measure the cube again from there. "
                if look_twice
                else "The position should be good enough, so I go down right away. "
            )
            + f"Then I go down to {depth} m below the top, close the fingers, and print if they hold something."
        ),
        lambda: (
            f"The robot says {episode.results[1]}, so now the cube can go to the plate. "
            "The hand has to go up first, or the cube would hit the other cubes on the way. At 0.15 m it is "
            "high enough. Then I move over the plate, go down until the cube is just above it, and open the "
            "fingers. At the end I move up, so that the fingers do not touch the cube any more."
        ),
    )
    answers = write_short_answers(episode, look_twice, depth)
    for think, code in zip(thoughts, answers, strict=True):
        yield f"{think()}\n{CODE_START}{code}{CODE_END}"


def write_own_math_answers(
    episode: Episode,
    look_twice: bool,
    depth: float,
) -> Iterator[str]:
    """Make the same moves from pixels, with the math done in words."""
    name = episode.scene.goals[0].cube
    yield f'print(robot.look("{name}"))\nprint(robot.look("plate"))'
    cube, cube_math = calculate_position(episode.results[-1].split("\n")[0])
    plate, plate_math = calculate_position(episode.results[-1].split("\n")[1])
    above = (
        f"robot.goto({cube.x:.3f}, {cube.y:.3f}, {cube.top + 0.08:.3f}, {cube.yaw:.0f})"
    )
    if look_twice:
        yield (
            f'{cube_math}\n{plate_math}\n{CODE_START}{above}\nprint(robot.look("{name}")){CODE_END}'
        )
        cube, cube_math = calculate_position(episode.results[-1])
        thinking, moves = cube_math, ""
    else:
        thinking, moves = f"{cube_math}\n{plate_math}", f"{above}\n"
    yield (
        f"{thinking}\n{CODE_START}{moves}"
        f"robot.goto({cube.x:.3f}, {cube.y:.3f}, {cube.top - depth:.3f})\n"
        f"print(robot.close()){CODE_END}"
    )
    yield (
        f"robot.goto({cube.x:.3f}, {cube.y:.3f}, 0.15)\n"
        f"robot.goto({plate.x:.3f}, {plate.y:.3f}, 0.15)\n"
        f"robot.goto({plate.x:.3f}, {plate.y:.3f}, {plate.top + 0.04:.3f})\n"
        "robot.open()\n"
        f"robot.goto({plate.x:.3f}, {plate.y:.3f}, 0.15)"
    )


def calculate_position(line: str) -> tuple[Measurement, str]:
    """Do the camera math in words, from a line that the robot printed."""
    name, _, numbers = line.partition(":")
    words = numbers.split()
    sighting = Sighting(
        name=name,
        column=int(words[1]),
        row=int(words[3]),
        depth=float(words[5]),
        yaw=float(words[7]),
    )
    row_offset, column_offset = sighting.row - 320, sighting.column - 320
    x = 0.6 + row_offset * sighting.depth / 600
    y = column_offset * sighting.depth / 600
    top = 1 - sighting.depth
    math_text = (
        f"{name}: {sighting.row} - 320 = {row_offset}. "
        f"{row_offset} * {sighting.depth:.3f} = {row_offset * sighting.depth:.1f}. "
        f"/ 600 = {x - 0.6:.3f}. x = {x:.3f}. "
        f"{sighting.column} - 320 = {column_offset}. "
        f"{column_offset} * {sighting.depth:.3f} = {column_offset * sighting.depth:.1f}. "
        f"y = {y:.3f}. top = {top:.3f}."
    )
    return Measurement(name, x, y, top, sighting.yaw), math_text
