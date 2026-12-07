"""Data-driven pages made of clickable buttons.

A page layout lives in ``data/layouts/<page>.json``::

    {
      "title": "app_title",
      "background": "background",
      "buttons": [
        {"id": "hello", "text": "hello", "x": 860, "y": 440, "width": 200, "height": 100,
         "action": "goto:other_page"}
      ]
    }

Coordinates use the design resolution from ``data/config.json``; texts are
keys of the language files (unknown keys are displayed as-is).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from core.app import AppContext

log = logging.getLogger(__name__)

QUIT = "__quit__"
"""Return this from a click handler to close the application."""

DEFAULT_FONT_SIZE = 40


@dataclass
class Button:
    """A rectangular button, in design coordinates."""

    id: str
    text: str
    x: int
    y: int
    width: int
    height: int
    action: str | None = None
    font_size: int = DEFAULT_FONT_SIZE
    pressed: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Button:
        return cls(
            id=str(data["id"]),
            text=str(data.get("text", data["id"])),
            x=int(data["x"]),
            y=int(data["y"]),
            width=int(data["width"]),
            height=int(data["height"]),
            action=data.get("action"),
            font_size=int(data.get("font_size", DEFAULT_FONT_SIZE)),
        )

    @property
    def rect(self) -> tuple[int, int, int, int]:
        return self.x, self.y, self.width, self.height

    def contains(self, pos: tuple[float, float]) -> bool:
        px, py = pos
        return self.x <= px < self.x + self.width and self.y <= py < self.y + self.height


@dataclass
class Layout:
    """Everything displayed on a page."""

    buttons: list[Button] = field(default_factory=list)
    background: str = "background"
    title: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Layout:
        return cls(
            buttons=[Button.from_dict(item) for item in data.get("buttons", [])],
            background=str(data.get("background", "background")),
            title=data.get("title"),
        )

    @classmethod
    def load(cls, path: Path) -> Layout:
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


class ButtonGroup:
    """Turn mouse presses and releases into button clicks.

    A click happens when the mouse is pressed *and* released over the same button.
    """

    def __init__(self, buttons: list[Button]) -> None:
        self.buttons = buttons

    def button_at(self, pos: tuple[float, float]) -> Button | None:
        # The last drawn button is on top, so search from the end.
        for button in reversed(self.buttons):
            if button.contains(pos):
                return button
        return None

    def press(self, pos: tuple[float, float]) -> Button | None:
        button = self.button_at(pos)
        if button is not None:
            button.pressed = True
        return button

    def release(self, pos: tuple[float, float]) -> Button | None:
        clicked = None
        for button in self.buttons:
            if button.pressed and button.contains(pos):
                clicked = button
            button.pressed = False
        return clicked


def default_action(button: Button) -> str | None:
    """Run the action declared in the layout: ``goto:<page>``, ``quit`` or nothing."""
    action = (button.action or "").strip()
    if action == "quit":
        return QUIT
    if action.startswith("goto:"):
        return action.removeprefix("goto:").strip() or None
    log.info("button %r clicked", button.id)
    return None


ClickHandler = Callable[[Button, "AppContext"], "str | None"]


def run_layout_page(ctx: AppContext, page_name: str, on_click: ClickHandler) -> str | None:
    """Display *page_name* until the user leaves it.

    Returns the name of the next page, or ``None`` to quit the application.
    """
    import pygame

    layout = Layout.load(ctx.app_dir / "data" / "layouts" / f"{page_name}.json")
    group = ButtonGroup(layout.buttons)
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                group.press(ctx.to_design(event.pos))
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                clicked = group.release(ctx.to_design(event.pos))
                if clicked is not None:
                    result = on_click(clicked, ctx)
                    if result == QUIT:
                        return None
                    if result:
                        return result
        draw_layout(ctx, layout)
        pygame.display.flip()
        if not ctx.tick():
            return None


def draw_layout(ctx: AppContext, layout: Layout) -> None:
    """Draw *layout* on the window."""
    import pygame

    screen = ctx.screen
    screen.fill(ctx.color(layout.background))
    if layout.title:
        surface = ctx.font(96).render(ctx.text(layout.title), True, ctx.color("accent"))
        screen.blit(surface, surface.get_rect(midtop=(screen.get_width() // 2, ctx.px(80))))
    for button in layout.buttons:
        rect = pygame.Rect(ctx.scale_rect(button.rect))
        color = ctx.color("button_pressed" if button.pressed else "button")
        pygame.draw.rect(screen, color, rect, border_radius=ctx.px(8))
        label = ctx.font(button.font_size).render(ctx.text(button.text), True, ctx.color("text"))
        screen.blit(label, label.get_rect(center=rect.center))
