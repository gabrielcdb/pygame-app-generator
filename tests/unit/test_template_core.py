"""Unit tests for the runtime code copied into every generated application."""

import pytest

pytestmark = pytest.mark.usefixtures("template_core")


# --- scaling -------------------------------------------------------------------
@pytest.mark.parametrize(
    ("screen", "scale", "offset"),
    [
        ((1920, 1080), 1.0, (0, 0)),
        ((3840, 2160), 2.0, (0, 0)),
        ((1920, 1200), 1.0, (0, 60)),  # taller screen: bands top and bottom
        ((2560, 1080), 1.0, (320, 0)),  # wider screen: bands left and right
        ((1280, 1024), 2 / 3, (0, 152)),
    ],
)
def test_compute_scale(screen, scale, offset):
    from core.scaling import compute_scale

    got_scale, got_offset = compute_scale((1920, 1080), screen)
    assert got_scale == pytest.approx(scale)
    assert got_offset == offset


def test_compute_scale_rejects_empty_sizes():
    from core.scaling import compute_scale

    with pytest.raises(ValueError):
        compute_scale((0, 1080), (100, 100))
    with pytest.raises(ValueError):
        compute_scale((1920, 1080), (100, 0))


def test_scale_rect():
    from core.scaling import scale_rect

    assert scale_rect((100, 50, 200, 100), 0.5) == (50, 25, 100, 50)


# --- colours -------------------------------------------------------------------
def test_parse_colors_with_aliases_comments_and_blank_lines():
    from core.colors import parse_colors

    text = "# palette\nteal = (56, 149, 161)\n\nwhite=(255,255,255)  # inline\nbutton = teal\n"
    assert parse_colors(text) == {
        "teal": (56, 149, 161),
        "white": (255, 255, 255),
        "button": (56, 149, 161),
    }


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("nothing here", "expected"),
        ("a = (1, 2)", "unknown colour"),
        ("a = (1, 2, 300)", "0-255"),
        ("a = missing", "unknown colour"),
    ],
)
def test_parse_colors_errors(text, message):
    from core.colors import parse_colors

    with pytest.raises(ValueError, match=message):
        parse_colors(text)


def test_bundled_colour_file_defines_the_theme(tmp_path):
    from conftest import TEMPLATE_APP
    from core.colors import load_colors

    colors = load_colors(TEMPLATE_APP / "data" / "graphics" / "colors.txt")
    for role in ("background", "text", "button", "button_pressed", "accent"):
        assert role in colors
    assert colors["button"] == colors["teal"]


# --- languages -----------------------------------------------------------------
def test_parse_texts_keeps_equal_signs_in_values():
    from core.languages import parse_texts

    assert parse_texts("# c\n\nformula = a = b\nhello=Hi\n") == {"formula": "a = b", "hello": "Hi"}


def test_parse_texts_error():
    from core.languages import parse_texts

    with pytest.raises(ValueError, match="line 2"):
        parse_texts("ok = 1\nbroken line")


def test_load_texts_falls_back_to_english(tmp_path):
    from core.languages import load_texts

    (tmp_path / "en.txt").write_text("hello = Hello\nquit = Quit\n", encoding="utf-8")
    (tmp_path / "fr.txt").write_text("hello = Bonjour\n", encoding="utf-8")
    assert load_texts(tmp_path, "fr") == {"hello": "Bonjour", "quit": "Quit"}
    assert load_texts(tmp_path, "de") == {"hello": "Hello", "quit": "Quit"}


def test_bundled_languages_have_the_same_keys():
    from conftest import TEMPLATE_APP
    from core.languages import load_texts

    folder = TEMPLATE_APP / "data" / "languages"
    assert load_texts(folder, "en").keys() == load_texts(folder, "fr", fallback="fr").keys()


# --- ui --------------------------------------------------------------------------
def _buttons():
    from core.ui import Button

    return [Button("a", "a", 0, 0, 100, 50), Button("b", "b", 50, 0, 100, 50)]


def test_click_needs_press_and_release_on_the_same_button():
    from core.ui import ButtonGroup

    group = ButtonGroup(_buttons())
    assert group.press((10, 10)).id == "a"
    assert group.release((10, 10)).id == "a"
    group.press((10, 10))
    assert group.release((500, 500)) is None


def test_release_resets_every_pressed_button():
    from core.ui import ButtonGroup

    buttons = _buttons()
    group = ButtonGroup(buttons)
    buttons[0].pressed = buttons[1].pressed = True
    group.release((1000, 1000))
    assert not any(b.pressed for b in buttons)


def test_topmost_button_wins():
    from core.ui import ButtonGroup

    assert ButtonGroup(_buttons()).button_at((75, 10)).id == "b"


@pytest.mark.parametrize(
    ("action", "expected"),
    [(None, None), ("quit", "__quit__"), ("goto:settings", "settings"), ("goto:", None)],
)
def test_default_action(action, expected):
    from core.ui import Button, default_action

    assert default_action(Button("x", "x", 0, 0, 1, 1, action=action)) == expected


def test_layout_from_dict_defaults():
    from core.ui import Layout

    layout = Layout.from_dict({"buttons": [{"id": "go", "x": 1, "y": 2, "width": 3, "height": 4}]})
    assert layout.background == "background"
    assert layout.title is None
    assert layout.buttons[0].text == "go"
    assert layout.buttons[0].rect == (1, 2, 3, 4)


# --- app -------------------------------------------------------------------------
def test_window_size_fits_the_desktop():
    from core.app import DEFAULT_CONFIG, window_size

    scale, size = window_size(dict(DEFAULT_CONFIG), (1920, 1080))
    assert scale == pytest.approx(0.9)
    assert size == (1728, 972)
    # Unknown desktop size: fall back to the design size.
    assert window_size(DEFAULT_CONFIG, (0, 0))[1] == (1728, 972)


def test_load_config_fills_defaults(tmp_path):
    from core.app import load_config

    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "config.json").write_text('{"fps": 60}', encoding="utf-8")
    config = load_config(tmp_path)
    assert config["fps"] == 60
    assert config["start_page"] == "home"


def test_context_helpers(tmp_path):
    from core.app import FALLBACK_COLOR, AppContext

    ctx = AppContext(tmp_path, {}, {"red": (255, 0, 0)}, {"hi": "Hello"}, None, 0.5)
    assert ctx.text("hi") == "Hello"
    assert ctx.text("raw label") == "raw label"
    assert ctx.color("red") == (255, 0, 0)
    assert ctx.color("nope") == FALLBACK_COLOR
    assert ctx.px(40) == 20
    assert ctx.px(0.1) == 1
    assert ctx.to_design((100, 50)) == (200, 100)
    assert ctx.scale_rect((10, 10, 10, 10)) == (5, 5, 5, 5)
