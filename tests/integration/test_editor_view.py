"""Drive the pygame editor with synthetic events, then run what it generated."""

from __future__ import annotations

from pathlib import Path

import pygame
import pytest

from pygame_appgen.editor.model import ADD_BUTTON, CANVAS, SAVE_BUTTON, TITLE_FIELD, EditorState
from pygame_appgen.editor.view import EditorView

pytestmark = pytest.mark.integration


def center(rect):
    x, y, w, h = rect
    return x + w // 2, y + h // 2


@pytest.fixture
def view(tmp_path: Path):
    pygame.init()
    surface = pygame.display.set_mode((1280, 720))
    view = EditorView(EditorState(), tmp_path)
    yield view, surface
    pygame.quit()


def click(view, pos, button=1):
    view.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=button, pos=pos))
    view.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, button=button, pos=pos))


def type_keys(view, text):
    for char in text:
        view.handle(pygame.event.Event(pygame.KEYDOWN, key=0, unicode=char))
    view.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode="\r"))


def test_build_and_save_an_app(view, tmp_path: Path):
    editor, surface = view
    state = editor.state

    # Rename the app: double-click the title, clear it, type a new one.
    editor.left_press(center(TITLE_FIELD), 1.0)
    editor.left_press(center(TITLE_FIELD), 1.1)
    assert state.editing == "title"
    state.buffer = ""
    type_keys(editor, "Space Game")
    assert state.title == "Space Game"

    # Add a button and drag it to the middle of the canvas.
    click(editor, center(ADD_BUTTON))
    (button,) = state.buttons
    grab = center(button.rect)
    target = center(CANVAS)
    editor.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=grab))
    editor.handle(pygame.event.Event(pygame.MOUSEMOTION, pos=target, rel=(0, 0), buttons=(1, 0, 0)))
    editor.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=target))
    assert center(button.rect) == target

    # Rename the button.
    editor.left_press(target, 5.0)
    editor.left_press(target, 5.1)
    state.buffer = ""
    type_keys(editor, "Start")
    assert button.label == "Start"

    # A second button, deleted with a right click.
    click(editor, center(ADD_BUTTON))
    click(editor, center(state.buttons[-1].rect), button=3)
    assert len(state.buttons) == 1

    editor.draw(surface)
    click(editor, center(SAVE_BUTTON))
    app_dir = tmp_path / "space_game"
    assert "Saved" in state.status
    layout = (app_dir / "data" / "layouts" / "home.json").read_text(encoding="utf-8")
    assert '"id": "button_1"' in layout
    assert "button_1 = Start" in (app_dir / "data/languages/en.txt").read_text(encoding="utf-8")


def test_escape_cancels_and_quit_closes(view):
    editor, _ = view
    editor.state.start_edit("title")
    editor.handle(pygame.event.Event(pygame.KEYDOWN, key=0, unicode="x"))
    editor.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_BACKSPACE, unicode=""))
    editor.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, unicode=""))
    assert editor.state.editing is None
    assert editor.state.title == "My App"
    assert editor.handle(pygame.event.Event(pygame.QUIT)) is False


def test_clicking_elsewhere_commits_the_edit(view):
    editor, _ = view
    editor.state.start_edit("title")
    editor.state.buffer = "Other"
    editor.left_press((5, 5), 1.0)
    assert editor.state.title == "Other"
    assert editor.state.editing is None
