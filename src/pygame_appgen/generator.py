"""Generate a pygame application skeleton from the bundled templates."""

from __future__ import annotations

import json
import logging
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path
from string import Template

from pygame_appgen.spec import DESIGN_SIZE, AppSpec, ButtonSpec, is_identifier

log = logging.getLogger(__name__)

#: Folders of a generated application (created even when they start empty).
APP_DIRECTORIES = (
    "core",
    "pages",
    "lib",
    "data/backgrounds",
    "data/fonts",
    "data/graphics",
    "data/languages",
    "data/layouts",
    "data/logo",
    "data/music",
    "data/saves",
)

_SKIPPED = {"__pycache__", ".DS_Store"}


def templates() -> Traversable:
    """Root of the template files shipped with the package."""
    return resources.files("pygame_appgen") / "templates"


def _copy_tree(source: Traversable, target: Path) -> list[Path]:
    written = []
    target.mkdir(parents=True, exist_ok=True)
    for entry in sorted(source.iterdir(), key=lambda item: item.name):
        if entry.name in _SKIPPED or entry.name.endswith(".pyc"):
            continue
        destination = target / entry.name
        if entry.is_dir():
            written += _copy_tree(entry, destination)
        else:
            destination.write_bytes(entry.read_bytes())
            written.append(destination)
    return written


def _append_texts(app_dir: Path, entries: dict[str, str]) -> None:
    """Add ``key = text`` entries to every language file of the application."""
    if not entries:
        return
    lines = "".join(f"{key} = {text}\n" for key, text in entries.items())
    for path in sorted((app_dir / "data" / "languages").glob("*.txt")):
        content = path.read_text(encoding="utf-8")
        if content and not content.endswith("\n"):
            content += "\n"
        _write_text(path, content + lines)


def _write_text(path: Path, text: str) -> None:
    # Always LF line endings, so generated files are identical on every OS.
    path.write_text(text, encoding="utf-8", newline="\n")


def _write_json(path: Path, data: object) -> None:
    _write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def generate_app(spec: AppSpec, parent_dir: Path, *, overwrite: bool = False) -> Path:
    """Create the application described by *spec* in ``parent_dir / spec.name``.

    Raises :class:`FileExistsError` if that folder exists and is not empty,
    unless *overwrite* is true (template files are then rewritten).
    """
    app_dir = Path(parent_dir) / spec.name
    if app_dir.exists() and any(app_dir.iterdir()) and not overwrite:
        raise FileExistsError(f"{app_dir} already exists and is not empty")

    for folder in APP_DIRECTORIES:
        (app_dir / folder).mkdir(parents=True, exist_ok=True)
    _copy_tree(templates() / "app", app_dir)
    _write_json(
        app_dir / "data" / "config.json",
        {
            "title": spec.title,
            "language": spec.language,
            "design_size": list(DESIGN_SIZE),
            "fps": 30,
            "start_page": "home",
            "font": None,
            "screen_fraction": 0.9,
        },
    )
    _append_texts(app_dir, {"app_title": spec.title})
    add_page(app_dir, "home", title="app_title", buttons=spec.buttons, overwrite=overwrite)
    # Keep empty asset folders when the application is put under version control.
    for folder in APP_DIRECTORIES:
        path = app_dir / folder
        if not any(path.iterdir()):
            (path / ".gitkeep").touch()
    log.debug("generated %s", app_dir)
    return app_dir


def add_page(
    app_dir: Path,
    page_name: str,
    *,
    title: str | None = None,
    buttons: list[ButtonSpec] | None = None,
    overwrite: bool = False,
) -> Path:
    """Add the page *page_name* (module + layout) to a generated application.

    Without *buttons* the page gets a single "Back" button leading to ``home``.
    Returns the path of the new page module.
    """
    app_dir = Path(app_dir)
    if not is_identifier(page_name):
        raise ValueError(f"invalid page name {page_name!r}: use letters, digits and '_'")
    if not (app_dir / "pages").is_dir() or not (app_dir / "core").is_dir():
        raise FileNotFoundError(f"{app_dir} is not a generated application")
    module = app_dir / "pages" / f"{page_name}.py"
    layout = app_dir / "data" / "layouts" / f"{page_name}.json"
    if not overwrite and (module.exists() or layout.exists()):
        raise FileExistsError(f"page {page_name!r} already exists in {app_dir}")

    if buttons is None:
        width, height = DESIGN_SIZE
        buttons = [
            ButtonSpec("back", x=(width - 300) // 2, y=height - 250, width=300, action="goto:home")
        ]
    template = Template((templates() / "page.py").read_text(encoding="utf-8"))
    _write_text(module, template.substitute(page_name=page_name))
    layout.parent.mkdir(parents=True, exist_ok=True)
    _write_json(
        layout,
        {
            "title": title or page_name,
            "background": "background",
            "buttons": [button.to_layout() for button in buttons],
        },
    )
    _append_texts(app_dir, {b.id: b.label for b in buttons if b.label is not None})
    return module
