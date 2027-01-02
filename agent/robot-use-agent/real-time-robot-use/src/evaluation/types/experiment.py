from dataclasses import dataclass, field

from agent.types.options import Options
from agent.types.style import Style


@dataclass(frozen=True)
class Experiment:
    name: str
    style: Style = Style.SHORT
    has_practiced: bool = True
    has_copied: bool = True
    options: Options = field(default_factory=Options)
