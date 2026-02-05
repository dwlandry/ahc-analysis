"""Render context for carrying state through rendering operations."""

from dataclasses import dataclass, field
from typing import List, Optional, Union

from ..converters.coordinates import emu_to_pixels_float
from ..converters.colors import ColorValue


@dataclass
class RenderContext:
    """
    Context for rendering operations.

    Carries coordinate transformation state, accumulated warnings,
    and default style values through the render call chain.
    Enables nested group transformations via child contexts.
    """

    offset_x: float = 0.0  # Accumulated X offset in pixels
    offset_y: float = 0.0  # Accumulated Y offset in pixels
    warnings: List[str] = field(default_factory=list)

    # Default colors for unresolved references
    default_fill: str = "#333333"
    default_stroke: str = "#666666"
    default_text_color: str = "#FFFFFF"

    def to_pixels(self, emu: int) -> float:
        """
        Convert EMU to pixels.

        Args:
            emu: Value in English Metric Units

        Returns:
            Value in pixels as float
        """
        return emu_to_pixels_float(emu)

    def to_position(self, emu_x: int, emu_y: int) -> tuple[float, float]:
        """
        Convert EMU coordinates to positioned pixels.

        Applies accumulated offset from parent groups.

        Args:
            emu_x: X coordinate in EMU
            emu_y: Y coordinate in EMU

        Returns:
            Tuple of (x, y) in pixels with offset applied
        """
        return (
            self.to_pixels(emu_x) + self.offset_x,
            self.to_pixels(emu_y) + self.offset_y,
        )

    def child_context(self, group_x: int, group_y: int) -> "RenderContext":
        """
        Create child context for nested group.

        Child context accumulates parent offset plus group position.
        Shares the same warnings list for unified warning collection.

        Args:
            group_x: Group X position in EMU
            group_y: Group Y position in EMU

        Returns:
            New RenderContext with accumulated offset
        """
        return RenderContext(
            offset_x=self.offset_x + self.to_pixels(group_x),
            offset_y=self.offset_y + self.to_pixels(group_y),
            warnings=self.warnings,  # Share warnings list
            default_fill=self.default_fill,
            default_stroke=self.default_stroke,
            default_text_color=self.default_text_color,
        )

    def resolve_color(
        self,
        color: Optional[Union[ColorValue, str]],
        default: str = "none",
    ) -> str:
        """
        Resolve color to CSS value.

        Handles:
        - None -> return default
        - ColorValue -> return color.to_css_rgba()
        - str starting with "GL." or "Gem." -> log warning, return default
        - Other str -> return as-is (assume CSS color)

        Args:
            color: Color value to resolve (ColorValue, string, or None)
            default: Default CSS color if color is None or unresolvable

        Returns:
            CSS color string
        """
        if color is None:
            return default

        if isinstance(color, ColorValue):
            return color.to_css_rgba()

        if isinstance(color, str):
            if color.startswith("GL.") or color.startswith("Gem."):
                # Unresolved style reference - use default, log warning
                self.warnings.append(f"Unresolved color reference: {color}")
                return default
            return color

        return default
