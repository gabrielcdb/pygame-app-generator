"""Pygame front-end of the editor."""

from __future__ import annotations

import logging
import time
from pathlib import Path

import pygame

from pygame_appgen.editor.model import (
    ADD_BUTTON,
    CANVAS,
    SAVE_BUTTON,
    TITLE,
    TITLE_FIELD,
    WINDOW_SIZE,
    EditorState,
    contains,
)

log = logging.getLogger(__name__)

BACKGROUND = (48, 48, 48)
PANEL = (30, 30, 30)
TEXT = (255, 255, 255)
MUTED = (168, 152, 116)
ACCENT = (212, 175, 55)
BUTTON = (56, 149, 161)
BUTTON_ACTIVE = (146, 89, 175)
HINT = "Double-click a text to edit it (Enter to confirm), drag to move, right-click to delete."


class EditorView:
    """Handles events and drawing for an :class:`EditorState`."""

    def __init__(self, state: EditorState, output_dir: Path) -> None:
        self.state = state
        self.output_dir = Path(output_dir)
        self.font = pygame.font.Font(None, 30)
        self.big_font = pygame.font.Font(None, 44)

    # --- events -------------------------------------------------------------------
    def handle(self, event: pygame.event.Event) -> bool:
        """Process one event; return ``False`` when the editor should close."""
        state = self.state
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.left_press(event.pos, time.monotonic())
        elif event.type == pygame.MOUSEMOTION:
            state.drag_to(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            state.end_drag()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            state.delete_at(event.pos)
        elif event.type == pygame.KEYDOWN and state.editing is not None:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                state.commit_edit()
            elif event.key == pygame.K_ESCAPE:
                state.cancel_edit()
            elif event.key == pygame.K_BACKSPACE:
                state.backspace()
            else:
                state.type_text(event.unicode)
        return True

    def left_press(self, pos: tuple[int, int], now: float) -> None:
        state = self.state
        button = state.button_at(pos)
        target = TITLE if contains(TITLE_FIELD, pos) else (button.id if button else None)
        if state.editing is not None and state.editing != target:
            state.commit_edit()
        if contains(ADD_BUTTON, pos):
            state.add_button()
        elif contains(SAVE_BUTTON, pos):
            state.save(self.output_dir)
        elif target is not None and state.is_double_click(target, now):
            state.end_drag()
            state.start_edit(target)
        elif button is not None:
            state.start_drag(pos)

    # --- drawing --------------------------------------------------------------------
    def _text(self, surface, text, rect, font=None, color=TEXT, align="center") -> None:
        rendered = (font or self.font).render(text, True, color)
        r = pygame.Rect(rect)
        if align == "center":
            position = rendered.get_rect(center=r.center)
        else:
            position = rendered.get_rect(midleft=(r.x + 12, r.centery))
        surface.blit(rendered, position)

    def draw(self, surface: pygame.Surface) -> None:
        state = self.state
        blink = time.monotonic() % 1 < 0.5
        surface.fill(BACKGROUND)
        pygame.draw.rect(surface, PANEL, (0, 0, 260, WINDOW_SIZE[1]))
        self._text(surface, "App generator", (0, 40, 260, 60), self.big_font, ACCENT)
        for rect, label in ((ADD_BUTTON, "+ Button"), (SAVE_BUTTON, "Save")):
            pygame.draw.rect(surface, BUTTON, rect, border_radius=6)
            self._text(surface, label, rect)

        editing_title = state.editing == TITLE
        pygame.draw.rect(surface, TEXT if editing_title else MUTED, TITLE_FIELD, 2, 6)
        title = state.buffer + ("|" if blink else "") if editing_title else state.title
        self._text(surface, title, TITLE_FIELD, self.big_font, align="left")

        pygame.draw.rect(surface, BACKGROUND, CANVAS)
        pygame.draw.rect(surface, MUTED, CANVAS, 1)
        self._text(
            surface, "home page", (CANVAS[0], CANVAS[1] - 26, 200, 24), color=MUTED, align="left"
        )
        for button in state.buttons:
            active = state.dragging is button or state.editing == button.id
            pygame.draw.rect(surface, BUTTON_ACTIVE if active else BUTTON, button.rect, 0, 4)
            label = button.label
            if state.editing == button.id:
                label = state.buffer + ("|" if blink else "")
            self._text(surface, label, button.rect)

        self._text(surface, HINT, (280, 676, 960, 22), color=MUTED, align="left")
        self._text(surface, state.status, (280, 698, 960, 22), align="left")


def run_editor(
    output_dir: Path,
    *,
    state: EditorState | None = None,
    max_frames: int | None = None,
    screenshot: Path | None = None,
    fps: int = 30,
) -> EditorState:
    """Open the editor window; generated apps are written to *output_dir*."""
    pygame.init()
    try:
        surface = pygame.display.set_mode(WINDOW_SIZE)
        pygame.display.set_caption("App generator")
        view = EditorView(state or EditorState(), output_dir)
        clock = pygame.time.Clock()
        frame = 0
        running = True
        while running:
            for event in pygame.event.get():
                running = view.handle(event) and running
            view.draw(surface)
            pygame.display.flip()
            clock.tick(fps)
            frame += 1
            if max_frames is not None and frame >= max_frames:
                running = False
        if screenshot is not None:
            pygame.image.save(surface, str(screenshot))
        return view.state
    finally:
        pygame.quit()
