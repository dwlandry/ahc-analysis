"""Renderer module for converting AHC elements to SVG.

This module provides the complete rendering pipeline for AHC documents:
- Element renderers for shapes, text, and containers
- HTML5 output generation with embedded SVG
- Render context for coordinate transformation and style resolution

Usage:
    from ahc_parser.renderer import render_display_to_html
    from ahc_parser.parser import parse_ahc_file

    display = parse_ahc_file("path/to/display.di")
    warnings = render_display_to_html(display, "output.html")
"""

from .context import RenderContext
from .registry import render_element, register_renderer, get_registered_renderers

# Import renderer modules to register handlers
from . import shapes  # noqa: F401 - registers Rectangle, RoundedRectangle, Line, Triangle, Freeform
from . import text  # noqa: F401 - registers Text, DataLink
from . import containers  # noqa: F401 - registers Group, Unknown

# Import HTML output functions
from .html import render_display_to_html, render_display_to_svg, render_to_string

# Import style constants
from .styles import (
    DEFAULT_BG_COLOR,
    DEFAULT_ACCENT_COLOR,
    DEFAULT_TEXT_COLOR,
    DEFAULT_DATA_COLOR,
    DEFAULT_WARNING_COLOR,
    DEFAULT_FONT_FAMILY,
    DEFAULT_MONO_FONT,
    DEFAULT_FONT_SIZE,
    DEFAULT_STROKE_WIDTH,
)


def render_ahc_file(ahc_path: str, output_path: str) -> list[str]:
    """
    Convenience function to render AHC file to HTML.

    Parses the AHC file and renders it to a self-contained HTML5 document.

    Args:
        ahc_path: Path to AHC file (.di, .gc, etc.)
        output_path: Path to write HTML output

    Returns:
        List of warnings encountered during rendering

    Raises:
        ValueError: If document is not a Display type
    """
    from ..parser import parse_ahc_file as _parse

    doc = _parse(ahc_path)
    if doc.element_type != "Display":
        raise ValueError(f"Can only render Display documents, got {doc.element_type}")
    return render_display_to_html(doc, output_path)


__all__ = [
    # Context
    "RenderContext",
    # Registry
    "render_element",
    "register_renderer",
    "get_registered_renderers",
    # HTML output
    "render_display_to_html",
    "render_display_to_svg",
    "render_to_string",
    "render_ahc_file",
    # Style constants
    "DEFAULT_BG_COLOR",
    "DEFAULT_ACCENT_COLOR",
    "DEFAULT_TEXT_COLOR",
    "DEFAULT_DATA_COLOR",
    "DEFAULT_WARNING_COLOR",
    "DEFAULT_FONT_FAMILY",
    "DEFAULT_MONO_FONT",
    "DEFAULT_FONT_SIZE",
    "DEFAULT_STROKE_WIDTH",
]
