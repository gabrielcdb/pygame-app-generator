"""Shared fixtures; every test runs pygame headless."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

TEMPLATE_APP = Path(__file__).resolve().parents[1] / "src" / "pygame_appgen" / "templates" / "app"


def _forget_app_modules() -> None:
    for name in list(sys.modules):
        if name in ("core", "pages") or name.startswith(("core.", "pages.")):
            del sys.modules[name]


@pytest.fixture
def template_core(monkeypatch):
    """Make the template's ``core`` package importable, then clean it up."""
    _forget_app_modules()
    monkeypatch.syspath_prepend(str(TEMPLATE_APP))
    yield
    _forget_app_modules()
