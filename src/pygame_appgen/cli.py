"""Command-line interface: ``pygame-appgen new|add-page|editor``."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from pygame_appgen import __version__
from pygame_appgen.generator import add_page, generate_app
from pygame_appgen.spec import LANGUAGES, AppSpec

log = logging.getLogger("pygame_appgen")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pygame-appgen",
        description="Generate pygame application skeletons (pages, colour theme, language files).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command")

    new = sub.add_parser("new", help="generate a new application")
    new.add_argument("title", help='application title, e.g. "My App"')
    new.add_argument("-o", "--output", type=Path, default=Path.cwd(), help="parent folder")
    new.add_argument("--name", default="", help="folder name (default: derived from the title)")
    new.add_argument("--language", choices=LANGUAGES, default="en", help="default language")
    new.add_argument("--force", action="store_true", help="write into an existing folder")

    page = sub.add_parser("add-page", help="add a page to a generated application")
    page.add_argument("app_dir", type=Path, help="folder of the generated application")
    page.add_argument("page", help="page name (a valid Python identifier)")
    page.add_argument("--force", action="store_true", help="overwrite an existing page")

    editor = sub.add_parser("editor", help="open the visual editor (default command)")
    editor.add_argument("-o", "--output", type=Path, default=Path.cwd(), help="parent folder")
    editor.add_argument("--frames", type=int, help=argparse.SUPPRESS)
    editor.add_argument("--screenshot", type=Path, help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        if args.command == "new":
            spec = AppSpec(title=args.title, name=args.name, language=args.language)
            app_dir = generate_app(spec, args.output, overwrite=args.force)
            print(f"Created {app_dir}\nRun it with: python {app_dir / 'main.py'}")
        elif args.command == "add-page":
            module = add_page(args.app_dir, args.page, overwrite=args.force)
            print(f"Created {module}")
        else:
            from pygame_appgen.editor.view import run_editor

            output = getattr(args, "output", Path.cwd())
            run_editor(
                output,
                max_frames=getattr(args, "frames", None),
                screenshot=getattr(args, "screenshot", None),
            )
    except (FileExistsError, FileNotFoundError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")
    return 0
