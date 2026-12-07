"""Fit a fixed design resolution onto any screen while keeping its aspect ratio."""

from __future__ import annotations


def compute_scale(
    design_size: tuple[int, int], screen_size: tuple[int, int]
) -> tuple[float, tuple[int, int]]:
    """Return ``(scale, (offset_x, offset_y))`` to letterbox *design_size* in *screen_size*.

    The scale is the largest factor that fits the whole design on the screen;
    the offset centres the scaled design on the free axis.
    """
    design_w, design_h = design_size
    screen_w, screen_h = screen_size
    if design_w <= 0 or design_h <= 0:
        raise ValueError(f"design size must be positive, got {design_size}")
    if screen_w <= 0 or screen_h <= 0:
        raise ValueError(f"screen size must be positive, got {screen_size}")
    scale = min(screen_w / design_w, screen_h / design_h)
    offset = (round((screen_w - design_w * scale) / 2), round((screen_h - design_h * scale) / 2))
    return scale, offset


def scale_rect(rect: tuple[int, int, int, int], scale: float) -> tuple[int, int, int, int]:
    """Convert a rectangle from design coordinates to window coordinates."""
    x, y, w, h = rect
    return round(x * scale), round(y * scale), round(w * scale), round(h * scale)
