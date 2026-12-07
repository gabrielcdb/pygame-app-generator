"""The committed example must be exactly what the generator produces today."""

from __future__ import annotations

from pathlib import Path

import pytest

from pygame_appgen import AppSpec, add_page, generate_app

pytestmark = pytest.mark.integration

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "my_app"


def _files(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes().replace(b"\r\n", b"\n")
        for path in sorted(root.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts
    }


def test_example_is_up_to_date(tmp_path: Path):
    app_dir = generate_app(AppSpec("My App"), tmp_path)
    add_page(app_dir, "settings")
    assert _files(EXAMPLE) == _files(app_dir), "run: python scripts/build_examples.py"
