"""Regenerate ``examples/my_app`` and the README screenshots in ``docs/``.

Usage: ``python scripts/build_examples.py`` (runs headless).
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # keep examples/ free of __pycache__
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame  # noqa: E402

from pygame_appgen import AppSpec, add_page, generate_app  # noqa: E402
from pygame_appgen.editor.model import CANVAS, EditorState, PlacedButton  # noqa: E402
from pygame_appgen.editor.view import run_editor  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
DOCS = ROOT / "docs"


def build_example() -> Path:
    """The example shipped in the repository: ``pygame-appgen new "My App"`` + one page."""
    target = EXAMPLES / "my_app"
    shutil.rmtree(target, ignore_errors=True)
    app_dir = generate_app(AppSpec("My App"), EXAMPLES)
    add_page(app_dir, "settings")
    return app_dir


def editor_screenshot(path: Path, output_dir: Path) -> None:
    x, y = CANVAS[0], CANVAS[1]
    state = EditorState(
        title="Space Game",
        buttons=[
            PlacedButton("button_1", "Play", x + 405, y + 180, 150, 60),
            PlacedButton("button_2", "Options", x + 405, y + 270, 150, 60),
            PlacedButton("button_3", "Quit", x + 405, y + 360, 150, 60),
        ],
        status="Saved to ./space_game",
    )
    run_editor(output_dir, state=state, max_frames=1, screenshot=path)


def app_screenshot(app_dir: Path, path: Path) -> None:
    sys.path.insert(0, str(app_dir))
    from core.app import AppContext, load_config
    from core.colors import load_colors
    from core.languages import load_texts
    from core.ui import Layout, draw_layout

    pygame.init()
    try:
        scale = 0.5
        screen = pygame.display.set_mode((960, 540))
        ctx = AppContext(
            app_dir,
            load_config(app_dir),
            load_colors(app_dir / "data" / "graphics" / "colors.txt"),
            load_texts(app_dir / "data" / "languages", "en"),
            screen,
            scale,
        )
        draw_layout(ctx, Layout.load(app_dir / "data" / "layouts" / "home.json"))
        pygame.image.save(screen, str(path))
    finally:
        pygame.quit()
        sys.path.remove(str(app_dir))


def main() -> None:
    app_dir = build_example()
    DOCS.mkdir(exist_ok=True)
    editor_screenshot(DOCS / "editor.png", EXAMPLES)
    app_screenshot(app_dir, DOCS / "generated-app.png")
    print(f"Updated {app_dir} and {DOCS}")


if __name__ == "__main__":
    main()
