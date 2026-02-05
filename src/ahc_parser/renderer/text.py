"""Text and DataLink renderers for SVG output."""

from typing import Optional

import svg

from .registry import register_renderer
from .context import RenderContext
from .styles import (
    DEFAULT_FONT_FAMILY,
    DEFAULT_FONT_SIZE,
    DEFAULT_TEXT_COLOR,
)
from ..models.elements import Text


# Map AHC horizontal alignment to SVG text-anchor
ANCHOR_MAP = {"Left": "start", "Center": "middle", "Right": "end"}


@register_renderer("Text")
def render_text(text: Text, ctx: RenderContext) -> Optional[svg.Element]:
    """
    Render Text element to SVG.

    Handles:
    - Position from EMU coordinates
    - Horizontal alignment via text-anchor
    - Vertical centering (approximate)
    - Default font styling

    Note: Font resolution and reference expansion deferred to Phase 3.

    Args:
        text: Text element to render
        ctx: Render context

    Returns:
        SVG Text element
    """
    # Get base position with offset
    x, y = ctx.to_position(text.x, text.y)

    # Get element dimensions
    w = ctx.to_pixels(text.width) if text.width else 100
    h = ctx.to_pixels(text.height) if text.height else 20

    # Resolve text color
    color = ctx.resolve_color(text.foreground, DEFAULT_TEXT_COLOR)

    # Map horizontal alignment to SVG text-anchor
    text_anchor = ANCHOR_MAP.get(text.horizontal_alignment, "start")

    # Adjust X position based on text-anchor
    if text_anchor == "middle":
        x += w / 2
    elif text_anchor == "end":
        x += w

    # Vertical centering (use element height center)
    y += h / 2

    # Get label content (skip reference resolution for now - Phase 3)
    label = text.label if text.label else ""

    # Font settings (use defaults, font resolution is Phase 3)
    font_family = DEFAULT_FONT_FAMILY
    font_size = DEFAULT_FONT_SIZE

    return svg.Text(
        x=x,
        y=y,
        text=label,
        fill=color,
        font_family=font_family,
        font_size=font_size,
        text_anchor=text_anchor,
        dominant_baseline="middle",
        id=text.name,
    )
