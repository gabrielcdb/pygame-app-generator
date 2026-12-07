"""Generate applications into a temporary folder and run them."""

from __future__ import annotations

import json
import os
import py_compile
import subprocess
import sys
from pathlib import Path

import pytest

from pygame_appgen import AppSpec, ButtonSpec, add_page, generate_app
from pygame_appgen.generator import APP_DIRECTORIES

pytestmark = pytest.mark.integration


def run_app(app_dir: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    return subprocess.run(
        [sys.executable, str(app_dir / "main.py"), *args],
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
        cwd=app_dir.parent,  # the app must not depend on the working directory
    )


@pytest.fixture
def app_dir(tmp_path: Path) -> Path:
    return generate_app(AppSpec("Test App"), tmp_path)


def test_generated_tree(app_dir: Path):
    assert app_dir.name == "test_app"
    for folder in APP_DIRECTORIES:
        assert (app_dir / folder).is_dir(), folder
    for path in (
        "main.py",
        "core/app.py",
        "core/ui.py",
        "pages/home.py",
        "data/config.json",
        "data/layouts/home.json",
        "data/graphics/colors.txt",
        "data/languages/en.txt",
        "data/languages/fr.txt",
        "data/music/.gitkeep",
    ):
        assert (app_dir / path).is_file(), path
    assert not (app_dir / "data" / "layouts" / ".gitkeep").exists()
    assert not list(app_dir.rglob("__pycache__"))


def test_generated_python_compiles(app_dir: Path, tmp_path: Path):
    for source in app_dir.rglob("*.py"):
        py_compile.compile(str(source), cfile=str(tmp_path / "out.pyc"), doraise=True)
    assert 'PAGE_NAME = "home"' in (app_dir / "pages" / "home.py").read_text(encoding="utf-8")


def test_generated_config_and_texts(app_dir: Path):
    config = json.loads((app_dir / "data" / "config.json").read_text(encoding="utf-8"))
    assert config["title"] == "Test App"
    assert config["start_page"] == "home"
    english = (app_dir / "data" / "languages" / "en.txt").read_text(encoding="utf-8")
    assert english.endswith("app_title = Test App\n")


def test_generated_app_runs_headless(app_dir: Path):
    result = run_app(app_dir, "--frames", "5", "--verbose")
    assert result.returncode == 0, result.stderr
    assert "opening page 'home'" in result.stderr


def test_added_page_runs(app_dir: Path):
    module = add_page(app_dir, "settings")
    assert module == app_dir / "pages" / "settings.py"
    layout = json.loads((app_dir / "data/layouts/settings.json").read_text(encoding="utf-8"))
    assert layout["buttons"][0]["action"] == "goto:home"
    result = run_app(app_dir, "--frames", "3", "--page", "settings", "--verbose")
    assert result.returncode == 0, result.stderr
    assert "opening page 'settings'" in result.stderr


def test_custom_buttons_and_labels(tmp_path: Path):
    spec = AppSpec(
        "Quiz",
        language="fr",
        buttons=[ButtonSpec("play", 100, 100, label="Jouer", action="goto:game")],
    )
    app_dir = generate_app(spec, tmp_path)
    add_page(app_dir, "game", buttons=[ButtonSpec("stop", 0, 0, label="Stop", action="quit")])
    for language in ("en", "fr"):
        text = (app_dir / "data" / "languages" / f"{language}.txt").read_text(encoding="utf-8")
        assert "play = Jouer" in text
        assert "stop = Stop" in text
    assert run_app(app_dir, "--frames", "3", "--page", "game").returncode == 0


def test_generated_app_works_in_process(app_dir: Path, template_core):
    """Import the generated modules directly and drive a page with synthetic events."""
    import pygame

    sys.path.insert(0, str(app_dir))
    try:
        from core.app import AppContext, load_config
        from core.colors import load_colors
        from core.languages import load_texts
        from pages import home

        pygame.init()
        screen = pygame.display.set_mode((960, 540))
        config = load_config(app_dir)
        ctx = AppContext(
            app_dir,
            config,
            load_colors(app_dir / "data/graphics/colors.txt"),
            load_texts(app_dir / "data/languages", "en"),
            screen,
            0.5,
            max_frames=50,
        )
        # Click on the "quit" button (design 810..1110 x 570..670) at half scale.
        for event_type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            pygame.event.post(pygame.event.Event(event_type, button=1, pos=(480, 310)))
        assert home.run(ctx) is None
        assert ctx.frame == 0  # left on the first frame, before the budget ran out
    finally:
        sys.path.remove(str(app_dir))
        pygame.quit()


def test_existing_folder_is_protected(app_dir: Path):
    with pytest.raises(FileExistsError):
        generate_app(AppSpec("Test App"), app_dir.parent)
    with pytest.raises(FileExistsError):
        add_page(app_dir, "home")
    (app_dir / "pages" / "extra.py").write_text("# user code\n", encoding="utf-8")
    generate_app(AppSpec("Test App"), app_dir.parent, overwrite=True)
    assert (app_dir / "pages" / "extra.py").read_text(encoding="utf-8") == "# user code\n"
    english = (app_dir / "data" / "languages" / "en.txt").read_text(encoding="utf-8")
    assert english.count("app_title") == 1


def test_add_page_validation(tmp_path: Path, app_dir: Path):
    with pytest.raises(ValueError):
        add_page(app_dir, "../evil")
    with pytest.raises(FileNotFoundError):
        add_page(tmp_path / "nowhere", "page")
