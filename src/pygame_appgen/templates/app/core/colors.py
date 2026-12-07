"""Load the colour palette and theme from ``data/graphics/colors.txt``.

File format (blank lines and ``#`` comments are ignored)::

    teal = (56, 149, 161)   # a colour
    button = teal           # an alias to a colour defined above
"""

from __future__ import annotations

import re
from pathlib import Path

Color = tuple[int, int, int]

_RGB = re.compile(r"^\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)$")


def parse_colors(text: str) -> dict[str, Color]:
    """Parse the content of a colour file into ``{name: (r, g, b)}``."""
    colors: dict[str, Color] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        name, sep, value = (part.strip() for part in line.partition("="))
        if not sep or not name or not value:
            raise ValueError(f"line {number}: expected 'name = value', got {raw!r}")
        match = _RGB.match(value)
        if match:
            rgb = tuple(int(component) for component in match.groups())
            if any(component > 255 for component in rgb):
                raise ValueError(f"line {number}: colour components must be 0-255")
            colors[name] = rgb  # type: ignore[assignment]
        elif value in colors:
            colors[name] = colors[value]
        else:
            raise ValueError(f"line {number}: unknown colour {value!r}")
    return colors


def load_colors(path: Path) -> dict[str, Color]:
    """Read and parse a colour file."""
    return parse_colors(Path(path).read_text(encoding="utf-8"))
