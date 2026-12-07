"""Editor state and interactions, independent of pygame so they can be tested."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from pygame_appgen.generator import generate_app
from pygame_appgen.spec import DESIGN_SIZE, AppSpec, ButtonSpec

Rect = tuple[int, int, int, int]
Point = tuple[float, float]

WINDOW_SIZE = (1280, 720)
#: Preview of the generated home page; it shows the design resolution at half size.
CANVAS: Rect = (280, 130, 960, 540)
CANVAS_SCALE = DESIGN_SIZE[0] / CANVAS[2]
TITLE_FIELD: Rect = (280, 40, 960, 60)
ADD_BUTTON: Rect = (40, 130, 200, 60)
SAVE_BUTTON: Rect = (40, 610, 200, 60)
NEW_BUTTON_SIZE = (100, 50)
DOUBLE_CLICK_SECONDS = 0.25
TITLE = "title"


def contains(rect: Rect, pos: Point) -> bool:
    x, y, w, h = rect
    return x <= pos[0] < x + w and y <= pos[1] < y + h


@dataclass
class PlacedButton:
    """A button placed on the canvas (window coordinates)."""

    id: str
    label: str
    x: float
    y: float
    width: int = NEW_BUTTON_SIZE[0]
    height: int = NEW_BUTTON_SIZE[1]

    @property
    def rect(self) -> Rect:
        return round(self.x), round(self.y), self.width, self.height

    def to_spec(self) -> ButtonSpec:
        """Convert canvas coordinates to the generated app's design coordinates."""
        return ButtonSpec(
            self.id,
            x=round((self.x - CANVAS[0]) * CANVAS_SCALE),
            y=round((self.y - CANVAS[1]) * CANVAS_SCALE),
            width=round(self.width * CANVAS_SCALE),
            height=round(self.height * CANVAS_SCALE),
            label=self.label,
        )


@dataclass
class EditorState:
    """What the user is building, plus the current interaction."""

    title: str = "My App"
    buttons: list[PlacedButton] = field(default_factory=list)
    editing: str | None = None
    """``TITLE`` or the id of the button whose text is being typed."""
    buffer: str = ""
    status: str = "Add buttons, then click Save."
    dragging: PlacedButton | None = None
    _drag_offset: Point = (0.0, 0.0)
    _last_click: tuple[str | None, float] = (None, float("-inf"))
    _counter: int = 0

    # --- buttons -------------------------------------------------------------
    def add_button(self) -> PlacedButton:
        self._counter += 1
        step = 20 * ((self._counter - 1) % 10)
        button = PlacedButton(
            f"button_{self._counter}",
            f"Button {self._counter}",
            CANVAS[0] + 20 + step,
            CANVAS[1] + 20 + step,
        )
        self.buttons.append(button)
        return button

    def button_at(self, pos: Point) -> PlacedButton | None:
        for button in reversed(self.buttons):
            if contains(button.rect, pos):
                return button
        return None

    def find(self, button_id: str) -> PlacedButton | None:
        return next((b for b in self.buttons if b.id == button_id), None)

    def delete_at(self, pos: Point) -> bool:
        button = self.button_at(pos)
        if button is None:
            return False
        self.buttons.remove(button)
        if self.editing == button.id:
            self.cancel_edit()
        return True

    # --- dragging --------------------------------------------------------------
    def start_drag(self, pos: Point) -> bool:
        button = self.button_at(pos)
        if button is None:
            return False
        self.dragging = button
        self._drag_offset = (pos[0] - button.x, pos[1] - button.y)
        # Bring it to the front.
        self.buttons.remove(button)
        self.buttons.append(button)
        return True

    def drag_to(self, pos: Point) -> None:
        if self.dragging is None:
            return
        button = self.dragging
        cx, cy, cw, ch = CANVAS
        button.x = min(max(pos[0] - self._drag_offset[0], cx), cx + cw - button.width)
        button.y = min(max(pos[1] - self._drag_offset[1], cy), cy + ch - button.height)

    def end_drag(self) -> None:
        self.dragging = None

    # --- text editing ----------------------------------------------------------
    def is_double_click(self, target: str | None, now: float) -> bool:
        last_target, last_time = self._last_click
        self._last_click = (target, now)
        return (
            target is not None
            and target == last_target
            and now - last_time < (DOUBLE_CLICK_SECONDS)
        )

    def start_edit(self, target: str) -> None:
        if target == TITLE:
            self.buffer = self.title
        else:
            button = self.find(target)
            if button is None:
                raise KeyError(target)
            self.buffer = button.label
        self.editing = target

    def type_text(self, text: str) -> None:
        if self.editing is not None:
            self.buffer += "".join(ch for ch in text if ch.isprintable())

    def backspace(self) -> None:
        self.buffer = self.buffer[:-1]

    def commit_edit(self) -> None:
        text = " ".join(self.buffer.split())
        if self.editing == TITLE:
            self.title = text or self.title
        elif self.editing is not None and (button := self.find(self.editing)):
            button.label = text
        self.cancel_edit()

    def cancel_edit(self) -> None:
        self.editing = None
        self.buffer = ""

    # --- output ------------------------------------------------------------------
    def to_spec(self) -> AppSpec:
        return AppSpec(title=self.title, buttons=[b.to_spec() for b in self.buttons])

    def save(self, output_dir: Path) -> Path | None:
        """Generate the application; report the outcome in :attr:`status`."""
        try:
            app_dir = generate_app(self.to_spec(), output_dir)
        except (FileExistsError, ValueError, OSError) as error:
            self.status = f"Not saved: {error}"
            return None
        self.status = f"Saved to {app_dir}"
        return app_dir
