"""Window creation, shared application state and the page loop."""

from __future__ import annotations

import importlib
import json
import logging
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from core.colors import Color, load_colors
from core.languages import load_texts
from core.scaling import compute_scale, scale_rect

log = logging.getLogger(__name__)

DEFAULT_CONFIG: dict[str, Any] = {
    "title": "Application",
    "language": "en",
    "design_size": [1920, 1080],
    "fps": 30,
    "start_page": "home",
    "font": None,
    "screen_fraction": 0.9,
}

FALLBACK_COLOR: Color = (255, 0, 255)


def load_config(app_dir: Path) -> dict[str, Any]:
    """Read ``data/config.json``, filling in defaults for missing keys."""
    path = Path(app_dir) / "data" / "config.json"
    config = dict(DEFAULT_CONFIG)
    if path.is_file():
        config.update(json.loads(path.read_text(encoding="utf-8")))
    return config


@dataclass
class AppContext:
    """State shared by every page."""

    app_dir: Path
    config: dict[str, Any]
    colors: dict[str, Color]
    texts: dict[str, str]
    screen: Any
    scale: float
    max_frames: int | None = None
    frame: int = 0
    _clock: Any = None
    _fonts: dict[int, Any] = field(default_factory=dict)

    def text(self, key: str) -> str:
        """Translated text for *key* (the key itself when it is not translated)."""
        return self.texts.get(key, key)

    def color(self, name: str) -> Color:
        """Colour or theme alias from ``colors.txt``."""
        if name not in self.colors:
            log.warning("unknown colour %r", name)
        return self.colors.get(name, FALLBACK_COLOR)

    def px(self, value: float) -> int:
        """Convert a length from design pixels to window pixels."""
        return max(1, round(value * self.scale))

    def scale_rect(self, rect: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
        return scale_rect(rect, self.scale)

    def to_design(self, pos: tuple[int, int]) -> tuple[float, float]:
        """Convert a window position (e.g. the mouse) to design coordinates."""
        return pos[0] / self.scale, pos[1] / self.scale

    def font(self, size: int) -> Any:
        """A cached font of *size* design pixels, scaled for the window."""
        import pygame

        pixels = self.px(size)
        if pixels not in self._fonts:
            font_name = self.config.get("font")
            path = self.app_dir / "data" / "fonts" / font_name if font_name else None
            self._fonts[pixels] = pygame.font.Font(path, pixels)
        return self._fonts[pixels]

    def tick(self) -> bool:
        """Wait for the next frame; return ``False`` once ``max_frames`` is reached."""
        import pygame

        if self._clock is None:
            self._clock = pygame.time.Clock()
        self._clock.tick(self.config["fps"])
        self.frame += 1
        return self.max_frames is None or self.frame < self.max_frames


def enable_dpi_awareness() -> None:
    """On Windows, ask for real pixels instead of DPI-scaled ones."""
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.user32.SetProcessDPIAware()
        except (AttributeError, OSError):  # pragma: no cover - depends on the OS
            pass


def window_size(config: dict[str, Any], desktop: tuple[int, int]) -> tuple[float, tuple[int, int]]:
    """Return the scale and the window size fitting the design into *desktop*."""
    design = tuple(config["design_size"])
    if desktop[0] <= 0 or desktop[1] <= 0:
        desktop = design
    fraction = float(config.get("screen_fraction", 1.0))
    available = (int(desktop[0] * fraction), int(desktop[1] * fraction))
    scale, _ = compute_scale(design, available)
    return scale, (round(design[0] * scale), round(design[1] * scale))


def run(app_dir: Path, max_frames: int | None = None, start_page: str | None = None) -> int:
    """Open the window and run pages until the user quits."""
    import pygame

    app_dir = Path(app_dir)
    config = load_config(app_dir)
    colors = load_colors(app_dir / "data" / "graphics" / "colors.txt")
    texts = load_texts(app_dir / "data" / "languages", config["language"])

    enable_dpi_awareness()
    os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
    pygame.init()
    try:
        desktops = pygame.display.get_desktop_sizes()
        scale, size = window_size(config, desktops[0] if desktops else (0, 0))
        screen = pygame.display.set_mode(size)
        pygame.display.set_caption(texts.get("app_title", config["title"]))
        logo = app_dir / "data" / "logo" / "logo.png"
        if logo.is_file():
            pygame.display.set_icon(pygame.image.load(logo))

        ctx = AppContext(app_dir, config, colors, texts, screen, scale, max_frames)
        page: str | None = start_page or config["start_page"]
        while page is not None:
            log.debug("opening page %r", page)
            page = importlib.import_module(f"pages.{page}").run(ctx)
    finally:
        pygame.quit()
    return 0
