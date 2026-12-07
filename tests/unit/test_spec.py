import pytest

from pygame_appgen.spec import AppSpec, ButtonSpec, default_buttons, is_identifier, slugify


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("My Great App!", "my_great_app"),
        ("  Générateur  ", "g_n_rateur"),
        ("3D viewer", "app_3d_viewer"),
        ("class", "app_class"),
        ("!!!", "app"),
    ],
)
def test_slugify(title, expected):
    assert slugify(title) == expected
    assert is_identifier(slugify(title))


@pytest.mark.parametrize("name", ["home", "_x", "page2"])
def test_valid_identifiers(name):
    assert is_identifier(name)


@pytest.mark.parametrize("name", ["", "2page", "with space", "a-b", "def", "../evil"])
def test_invalid_identifiers(name):
    assert not is_identifier(name)


def test_button_label_is_kept_on_one_line():
    button = ButtonSpec("ok", 0, 0, label="  Hello\n  world ")
    assert button.label == "Hello world"


@pytest.mark.parametrize(
    "kwargs", [{"id": "bad id", "x": 0, "y": 0}, {"id": "ok", "x": 0, "y": 0, "width": 0}]
)
def test_button_validation(kwargs):
    with pytest.raises(ValueError):
        ButtonSpec(**kwargs)


def test_button_layout_uses_id_as_text_key():
    layout = ButtonSpec("go", 1, 2, 3, 4, action="goto:x").to_layout()
    assert layout == {
        "id": "go",
        "text": "go",
        "x": 1,
        "y": 2,
        "width": 3,
        "height": 4,
        "action": "goto:x",
    }
    assert "action" not in ButtonSpec("go", 1, 2).to_layout()


def test_app_spec_defaults():
    spec = AppSpec("  My   App ")
    assert spec.title == "My App"
    assert spec.name == "my_app"
    assert spec.language == "en"
    assert [b.id for b in spec.buttons] == [b.id for b in default_buttons()]


def test_app_spec_validation():
    with pytest.raises(ValueError, match="language"):
        AppSpec("x", language="de")
    with pytest.raises(ValueError, match="name"):
        AppSpec("x", name="not valid")
    with pytest.raises(ValueError, match="unique"):
        AppSpec("x", buttons=[ButtonSpec("a", 0, 0), ButtonSpec("a", 5, 5)])


def test_empty_title_gets_a_default():
    assert AppSpec("   ").title == "Application"
