import pytest

from pygame_appgen.editor.model import (
    CANVAS,
    CANVAS_SCALE,
    DOUBLE_CLICK_SECONDS,
    TITLE,
    EditorState,
    PlacedButton,
)


def test_add_button_gives_unique_ids_inside_the_canvas():
    state = EditorState()
    first, second = state.add_button(), state.add_button()
    assert first.id != second.id
    for button in (first, second):
        x, y, w, h = button.rect
        assert CANVAS[0] <= x and x + w <= CANVAS[0] + CANVAS[2]
        assert CANVAS[1] <= y and y + h <= CANVAS[1] + CANVAS[3]


def test_ids_stay_unique_after_deletion():
    state = EditorState()
    first = state.add_button()
    state.delete_at((first.x + 1, first.y + 1))
    assert state.add_button().id != first.id


def test_drag_keeps_the_grab_offset_and_clamps_to_the_canvas():
    state = EditorState()
    button = state.add_button()
    grab = (button.x + 10, button.y + 10)
    assert state.start_drag(grab)
    state.drag_to((grab[0] + 100, grab[1] + 50))
    assert button.rect[:2] == (round(grab[0] + 90), round(grab[1] + 40))
    state.drag_to((10_000, -10_000))
    assert button.x == CANVAS[0] + CANVAS[2] - button.width
    assert button.y == CANVAS[1]
    state.end_drag()
    state.drag_to((CANVAS[0] + 300, CANVAS[1] + 300))
    assert button.y == CANVAS[1]


def test_start_drag_on_empty_space_does_nothing():
    state = EditorState()
    assert not state.start_drag((0, 0))
    assert state.dragging is None


def test_delete_at():
    state = EditorState()
    button = state.add_button()
    assert not state.delete_at((0, 0))
    assert state.delete_at((button.x + 1, button.y + 1))
    assert state.buttons == []


def test_double_click_detection():
    state = EditorState()
    assert not state.is_double_click(TITLE, 10.0)
    assert state.is_double_click(TITLE, 10.0 + DOUBLE_CLICK_SECONDS / 2)
    assert not state.is_double_click(TITLE, 20.0)
    assert not state.is_double_click("button_1", 20.1)
    assert not state.is_double_click(None, 20.1)


def test_edit_title():
    state = EditorState()
    state.start_edit(TITLE)
    assert state.buffer == "My App"
    for _ in range(3):
        state.backspace()
    state.type_text(" Game\x08")
    state.commit_edit()
    assert state.title == "My Game"
    assert state.editing is None


def test_empty_title_is_ignored():
    state = EditorState(title="Keep")
    state.start_edit(TITLE)
    state.buffer = "   "
    state.commit_edit()
    assert state.title == "Keep"


def test_edit_button_label_and_cancel():
    state = EditorState()
    button = state.add_button()
    state.start_edit(button.id)
    state.buffer = "Play"
    state.commit_edit()
    assert button.label == "Play"
    state.start_edit(button.id)
    state.type_text("!!!")
    state.cancel_edit()
    assert button.label == "Play"
    with pytest.raises(KeyError):
        state.start_edit("missing")


def test_typing_without_editing_is_ignored():
    state = EditorState()
    state.type_text("abc")
    assert state.buffer == ""


def test_to_spec_maps_canvas_to_design_coordinates():
    state = EditorState(title="Demo")
    state.buttons.append(PlacedButton("go", "Go!", CANVAS[0] + 10, CANVAS[1] + 20, 100, 50))
    spec = state.to_spec()
    assert spec.name == "demo"
    (button,) = spec.buttons
    assert (button.x, button.y) == (round(10 * CANVAS_SCALE), round(20 * CANVAS_SCALE))
    assert (button.width, button.height) == (round(100 * CANVAS_SCALE), round(50 * CANVAS_SCALE))
    assert button.label == "Go!"


def test_save_reports_success_and_existing_folder(tmp_path):
    state = EditorState(title="Saved App")
    app_dir = state.save(tmp_path)
    assert app_dir == tmp_path / "saved_app"
    assert "Saved" in state.status
    assert state.save(tmp_path) is None
    assert state.status.startswith("Not saved")
