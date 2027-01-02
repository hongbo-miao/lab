from agent.types.style import Style

MEASURE = "robot.measure(name) gives x, y, top (meters) and yaw (degrees), more exact up close."
LOOK = (
    "robot.look(name) gives column, row, depth and yaw in the picture of a camera 1 m above the table, "
    "more exact up close. x = 0.6 + (row - 320) * depth / 600. y = (column - 320) * depth / 600. "
    "top = 1 - depth."
)
SYSTEM_PROMPT = (
    "You control a robot hand by writing Python. Variables stay between answers. {see} "
    "robot.goto(x, y, z, yaw) moves the hand. robot.close() returns True if it holds something. "
    "robot.open() lets go."
)


def get_system_prompt(style: Style) -> str:
    return SYSTEM_PROMPT.format(see=LOOK if style == Style.OWN_MATH else MEASURE)
