# pygame-appgen

[![CI](https://github.com/gabrielcdb/pygame-app-generator/actions/workflows/ci.yml/badge.svg)](https://github.com/gabrielcdb/pygame-app-generator/actions/workflows/ci.yml)

Generate ready-to-run **pygame application skeletons**: a window that scales to any
screen, data-driven pages made of buttons, a colour theme file and language files.
Use the command line, or lay out the home page in a small visual editor and press **Save**.

| Visual editor | Generated application |
| --- | --- |
| ![Editor](docs/editor.png) | ![Generated app](docs/generated-app.png) |

## Features

- **One command, one runnable app**: `pygame-appgen new "My App"` creates a project you
  can start right away with `python main.py`.
- **Resolution independent**: pages are designed at 1920x1080 and scaled to fit the
  screen, keeping the aspect ratio (mouse positions are converted back for you).
- **Pages as data**: each page is a small Python module plus a JSON layout (title,
  buttons, `goto:<page>` / `quit` actions). `pygame-appgen add-page` adds more.
- **Theme file**: `data/graphics/colors.txt` holds a palette and theme aliases
  (`button = teal`); edit one line to re-skin the whole app.
- **Translations**: `data/languages/en.txt` and `fr.txt` (`key = text`), chosen in
  `data/config.json`, with English as fallback for missing keys.
- **Visual editor**: name the app, add buttons, drag them, rename them with a
  double-click, delete them with a right-click, then generate the app.
- The generated app depends on nothing but `pygame-ce`.

## Installation

Requires Python 3.10+.

```bash
git clone https://github.com/gabrielcdb/pygame-app-generator.git
cd pygame-app-generator
python -m pip install .
```

## Usage

```bash
# Generate an application in ./my_app
pygame-appgen new "My App"
python my_app/main.py

# Options: parent folder, folder name, default language, write into an existing folder
pygame-appgen new "Mon Jeu" -o projects --name my_game --language fr --force

# Add a page (pages/settings.py + data/layouts/settings.json, with a "Back" button)
pygame-appgen add-page my_app settings
python my_app/main.py --page settings

# Open the visual editor; Save generates the app in the output folder
pygame-appgen editor -o projects
```

`python -m pygame_appgen` with no arguments also opens the editor.

**Editor controls**

| Action | Effect |
| --- | --- |
| Click **+ Button** | add a button to the home page preview |
| Drag a button | move it (it stays inside the preview) |
| Double-click the title or a button | edit its text; **Enter** confirms, **Esc** cancels |
| Right-click a button | delete it |
| Click **Save** | generate the application (an existing folder is never overwritten) |

The generated `main.py` accepts `--page NAME`, `--frames N` (quit after N frames, handy
for automated tests) and `--verbose`.

## The generated application

```
my_app/
  main.py               # entry point
  core/                 # runtime: window + page loop, scaling, colours, languages, buttons
  pages/home.py         # one module per page: customise on_click() here
  lib/                  # put extra libraries here, it is added to sys.path
  data/
    config.json         # title, language, design size, fps, start page, font
    layouts/home.json   # title and buttons of each page
    graphics/colors.txt # palette + theme aliases
    languages/en.txt    # texts (also fr.txt)
    backgrounds/ fonts/ logo/ music/ saves/   # asset folders (data/logo/logo.png = window icon)
```

A page layout looks like this; coordinates are in design pixels and `text` is a key
of the language files:

```json
{
  "title": "app_title",
  "background": "background",
  "buttons": [
    {"id": "play", "text": "play", "x": 810, "y": 410, "width": 300, "height": 100,
     "action": "goto:game"}
  ]
}
```

For custom behaviour, edit the page module:

```python
def on_click(button: Button, ctx: AppContext) -> str | None:
    if button.id == "play":
        return "game"          # open pages/game.py
    return default_action(button)  # goto:/quit from the layout
```

[`examples/my_app`](examples/my_app) is the output of `pygame-appgen new "My App"`
followed by `pygame-appgen add-page my_app settings`.

## Project structure

```
src/pygame_appgen/
  cli.py            # argparse command line
  spec.py           # AppSpec / ButtonSpec dataclasses, name validation
  generator.py      # generate_app() and add_page(): copy and fill the templates
  editor/model.py   # editor state (pure Python, unit-tested)
  editor/view.py    # pygame window of the editor
  templates/        # package data: the application skeleton and the page template
scripts/build_examples.py   # regenerates examples/ and docs/ screenshots
tests/unit/                 # spec, editor model, runtime code of the templates
tests/integration/          # generate apps in tmp dirs and run them headless, CLI, editor
```

The library can also be used from Python:

```python
from pathlib import Path
from pygame_appgen import AppSpec, ButtonSpec, add_page, generate_app

spec = AppSpec("Quiz", buttons=[ButtonSpec("play", 810, 490, 300, 100, label="Play",
                                           action="goto:game")])
app_dir = generate_app(spec, Path("projects"))
add_page(app_dir, "game")
```

## Development

```bash
python -m venv .venv
.venv/bin/pip install -e .[dev]     # Windows: .venv\Scripts\pip
ruff check . && ruff format --check .
pytest                              # runs headless (SDL dummy drivers)
python scripts/build_examples.py    # after changing the templates
```

## License

[MIT](LICENSE) © gabrielcdb
