"""ARGB color parsing and conversion to web formats."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class ColorValue:
    """
    Parsed ARGB color value.

    AHC uses ARGB format (#AARRGGBB) where alpha is first.
    Web uses RGBA where alpha is last.
    """
    a: int  # 0-255, alpha
    r: int  # 0-255, red
    g: int  # 0-255, green
    b: int  # 0-255, blue

    def to_css_rgba(self) -> str:
        """Convert to CSS rgba() format."""
        alpha = round(self.a / 255, 3)
        return f"rgba({self.r}, {self.g}, {self.b}, {alpha})"

    def to_css_hex(self) -> str:
        """Convert to CSS #RRGGBBAA format."""
        return f"#{self.r:02x}{self.g:02x}{self.b:02x}{self.a:02x}"

    def to_css_rgb(self) -> str:
        """Convert to CSS rgb() format (ignores alpha)."""
        return f"rgb({self.r}, {self.g}, {self.b})"


def parse_color(color_str: str) -> Optional[ColorValue]:
    """
    Parse ARGB hex color string to ColorValue.

    Handles formats:
    - #AARRGGBB (8 chars with hash, standard AHC format)
    - AARRGGBB (8 chars without hash)
    - #RRGGBB (6 chars, assumes FF alpha)
    - RRGGBB (6 chars without hash)

    Args:
        color_str: Color string to parse

    Returns:
        ColorValue or None if unparseable
    """
    color_str = color_str.strip()
    if color_str.startswith('#'):
        color_str = color_str[1:]

    try:
        if len(color_str) == 8:
            # AARRGGBB format
            a = int(color_str[0:2], 16)
            r = int(color_str[2:4], 16)
            g = int(color_str[4:6], 16)
            b = int(color_str[6:8], 16)
            return ColorValue(a=a, r=r, g=g, b=b)

        elif len(color_str) == 6:
            # RRGGBB format (assume opaque)
            r = int(color_str[0:2], 16)
            g = int(color_str[2:4], 16)
            b = int(color_str[4:6], 16)
            return ColorValue(a=255, r=r, g=g, b=b)

    except ValueError:
        pass

    return None  # Unparseable
