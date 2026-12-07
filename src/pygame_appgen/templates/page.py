"""The "${page_name}" page.

Its title and buttons are described in ``data/layouts/${page_name}.json``;
put the page's behaviour in :func:`on_click`.
"""

from __future__ import annotations

from core.app import AppContext
from core.ui import Button, default_action, run_layout_page

PAGE_NAME = "${page_name}"


def on_click(button: Button, ctx: AppContext) -> str | None:
    """Handle a click on *button*.

    Return the name of a page to open it, ``core.ui.QUIT`` to close the
    application, or ``None`` to stay on this page.
    """
    return default_action(button)


def run(ctx: AppContext) -> str | None:
    """Show the page; return the next page name, or ``None`` to quit."""
    return run_layout_page(ctx, PAGE_NAME, on_click)
