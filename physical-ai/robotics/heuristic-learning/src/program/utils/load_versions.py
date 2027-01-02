import pkgutil
from importlib import import_module
from types import ModuleType

from program import versions


def load_versions() -> dict[int, ModuleType]:
    """Return every version of the program, the oldest first."""
    names = [module.name for module in pkgutil.iter_modules(versions.__path__)]
    return {
        number: import_module(f"program.versions.version_{number}")
        for number in sorted(int(name.removeprefix("version_")) for name in names)
    }
