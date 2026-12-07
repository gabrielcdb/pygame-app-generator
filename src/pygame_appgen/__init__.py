"""Generate ready-to-run pygame application skeletons."""

from pygame_appgen.generator import add_page, generate_app
from pygame_appgen.spec import AppSpec, ButtonSpec

__all__ = ["AppSpec", "ButtonSpec", "add_page", "generate_app"]
__version__ = "1.0.0"
