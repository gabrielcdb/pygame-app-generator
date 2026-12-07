from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from pygame_appgen import __version__
from pygame_appgen.cli import main

pytestmark = pytest.mark.integration


def test_new_and_add_page(tmp_path: Path, capsys):
    assert main(["new", "Hello World", "-o", str(tmp_path), "--language", "fr"]) == 0
    app_dir = tmp_path / "hello_world"
    assert "Created" in capsys.readouterr().out
    assert '"language": "fr"' in (app_dir / "data" / "config.json").read_text(encoding="utf-8")
    assert main(["add-page", str(app_dir), "about"]) == 0
    assert (app_dir / "pages" / "about.py").is_file()


def test_custom_name(tmp_path: Path):
    main(["new", "Hello", "-o", str(tmp_path), "--name", "custom"])
    assert (tmp_path / "custom" / "main.py").is_file()


def test_errors_exit_with_status_1(tmp_path: Path, capsys):
    main(["new", "Twice", "-o", str(tmp_path)])
    with pytest.raises(SystemExit) as exc:
        main(["new", "Twice", "-o", str(tmp_path)])
    assert exc.value.code == 1
    assert "already exists" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        main(["add-page", str(tmp_path / "twice"), "not valid"])
    main(["new", "Twice", "-o", str(tmp_path), "--force"])


def test_editor_command_runs_headless(tmp_path: Path):
    shot = tmp_path / "editor.png"
    assert main(["editor", "-o", str(tmp_path), "--frames", "2", "--screenshot", str(shot)]) == 0
    assert shot.stat().st_size > 0


def test_module_entry_point():
    env = dict(os.environ, SDL_VIDEODRIVER="dummy")
    result = subprocess.run(
        [sys.executable, "-m", "pygame_appgen", "--version"],
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
    )
    assert result.returncode == 0
    assert __version__ in result.stdout
