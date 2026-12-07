"""Description of an application to generate."""

from __future__ import annotations

import keyword
import re
from dataclasses import dataclass, field
from typing import Any

DESIGN_SIZE = (1920, 1080)
LANGUAGES = ("en", "fr")
_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def is_identifier(name: str) -> bool:
    """True when *name* can be used as a Python module name / text key."""
    return bool(_IDENTIFIER.match(name)) and not keyword.iskeyword(name)


def slugify(title: str) -> str:
    """Turn a free-form title into a folder- and import-friendly name.

    >>> slugify("My Great App!")
    'my_great_app'
    """
    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")
    if not slug:
        return "app"
    if slug[0].isdigit() or keyword.iskeyword(slug):
        slug = f"app_{slug}"
    return slug


@dataclass
class ButtonSpec:
    """A button on a page, in design coordinates (see :data:`DESIGN_SIZE`).

    ``label`` is the displayed text; when it is ``None`` the button ``id`` must
    already be a key of the language files.
    """

    id: str
    x: int
    y: int
    width: int = 200
    height: int = 100
    label: str | None = None
    action: str | None = None

    def __post_init__(self) -> None:
        if not is_identifier(self.id):
            raise ValueError(f"invalid button id {self.id!r}: use letters, digits and '_'")
        if self.width <= 0 or self.height <= 0:
            raise ValueError(f"button {self.id!r} must have a positive size")
        if self.label is not None:
            # Language files hold one entry per line.
            self.label = " ".join(self.label.split())

    def to_layout(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "text": self.id,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
        }
        if self.action:
            data["action"] = self.action
        return data


def default_buttons() -> list[ButtonSpec]:
    """The buttons of a freshly generated home page."""
    width, height = DESIGN_SIZE
    return [
        ButtonSpec("hello", x=(width - 300) // 2, y=height // 2 - 130, width=300, height=100),
        ButtonSpec(
            "quit", x=(width - 300) // 2, y=height // 2 + 30, width=300, height=100, action="quit"
        ),
    ]


@dataclass
class AppSpec:
    """Everything needed to generate an application."""

    title: str
    name: str = ""
    language: str = "en"
    buttons: list[ButtonSpec] = field(default_factory=default_buttons)

    def __post_init__(self) -> None:
        self.title = " ".join(self.title.split()) or "Application"
        self.name = self.name or slugify(self.title)
        if not is_identifier(self.name):
            raise ValueError(f"invalid application name {self.name!r}")
        if self.language not in LANGUAGES:
            raise ValueError(f"unsupported language {self.language!r}, choose from {LANGUAGES}")
        ids = [button.id for button in self.buttons]
        if len(ids) != len(set(ids)):
            raise ValueError("button ids must be unique")
