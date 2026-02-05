"""Renderer module for converting AHC elements to SVG."""

from .context import RenderContext
from .registry import render_element, register_renderer, get_registered_renderers

# Import renderer modules to register handlers
from . import shapes  # noqa: F401 - registers shape renderers
from . import text  # noqa: F401 - registers Text, DataLink renderers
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

__all__ = [
    # Context
    "RenderContext",
    # Registry
    "render_element",
    "register_renderer",
    "get_registered_renderers",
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
