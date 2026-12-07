"""Load translated texts from ``data/languages/<code>.txt``.

File format (blank lines and lines starting with ``#`` are ignored)::

    hello = Hello
"""

from __future__ import annotations

import logging
from pathlib import Path

log = logging.getLogger(__name__)


def parse_texts(text: str) -> dict[str, str]:
    """Parse the content of a language file into ``{key: text}``."""
    texts: dict[str, str] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep or not key.strip():
            raise ValueError(f"line {number}: expected 'key = text', got {raw!r}")
        texts[key.strip()] = value.strip()
    return texts


def load_texts(languages_dir: Path, code: str, fallback: str = "en") -> dict[str, str]:
    """Load the texts for *code*, using *fallback* for keys it does not define."""
    languages_dir = Path(languages_dir)
    texts: dict[str, str] = {}
    for candidate in dict.fromkeys((fallback, code)):
        path = languages_dir / f"{candidate}.txt"
        if path.is_file():
            texts.update(parse_texts(path.read_text(encoding="utf-8")))
        else:
            log.warning("language file not found: %s", path)
    return texts
