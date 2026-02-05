"""
AHC Parser - Parse and convert DeltaV Adaptive Human Components files.

This package provides tools for:
- Parsing AHC XML files (Display, GemClass, StandardValue, ContextualDisplay)
- Converting EMU coordinates to pixels
- Converting ARGB hex colors to web RGBA format
- Structured data models for AHC elements

Usage:
    from ahc_parser import parse_ahc_file, emu_to_pixels, parse_color

    result = parse_ahc_file("path/to/file.ahc")
    pixels = emu_to_pixels(9525)  # Returns 1
    color = parse_color("#FF0000FF")  # Returns ColorValue(a=255, r=0, g=0, b=255)
"""

__version__ = "0.1.0"

# Public API
from .models import BaseElement
from .parser import parse_ahc_file, parse_ahc_string
from .converters import ColorValue, parse_color, emu_to_pixels, emu_to_pixels_float
from .errors import ParseWarning, ParseResult, ParseError, WarningSeverity

__all__ = [
    # Models
    "BaseElement",
    # Parser
    "parse_ahc_file",
    "parse_ahc_string",
    # Converters
    "ColorValue",
    "parse_color",
    "emu_to_pixels",
    "emu_to_pixels_float",
    # Errors
    "ParseWarning",
    "ParseResult",
    "ParseError",
    "WarningSeverity",
]
