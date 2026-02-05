"""Text and DataLink renderers for SVG output."""

from typing import Optional

import svg

from .registry import register_renderer
from .context import RenderContext
from .styles import (
    DEFAULT_FONT_FAMILY,
    DEFAULT_FONT_SIZE,
    DEFAULT_TEXT_COLOR,
    DEFAULT_MONO_FONT,
    DEFAULT_DATA_COLOR,
)
from ..models.elements import Text, DataLink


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


def get_placeholder(dl: DataLink) -> str:
    """
    Generate placeholder text for DataLink based on type.

    Research recommendation (DATA-02):
    - ScaledNumeric: "0.00" based on decimal_places
    - String: "[Data]" in brackets
    - Other: "---" fallback

    Args:
        dl: DataLink element

    Returns:
        Placeholder string
    """
    if dl.data_link_type == "ScaledNumeric":
        if dl.decimal_places > 0:
            return "0." + "0" * dl.decimal_places
        return "0"
    if dl.data_link_type == "String":
        return "[Data]"
    return "---"


@register_renderer("DataLink")
def render_datalink(dl: DataLink, ctx: RenderContext) -> Optional[svg.Element]:
    """
    Render DataLink element to SVG with placeholder value.

    DataLinks display live data values. For Phase 2, we render placeholder
    values that are visually distinct (monospace font, HMI green color).
    The class_ attribute preserves identity for future OPC binding (DATA-03).

    Args:
        dl: DataLink element to render
        ctx: Render context

    Returns:
        SVG Text element with placeholder
    """
    # Get base position with offset
    x, y = ctx.to_position(dl.x, dl.y)

    # Get element dimensions
    w = ctx.to_pixels(dl.width) if dl.width else 100
    h = ctx.to_pixels(dl.height) if dl.height else 20

    # Get placeholder text based on data type
    placeholder = get_placeholder(dl)

    # Resolve color with HMI green default
    color = ctx.resolve_color(dl.foreground, DEFAULT_DATA_COLOR)

    # Map horizontal alignment to SVG text-anchor
    text_anchor = ANCHOR_MAP.get(dl.horizontal_alignment, "start")

    # Adjust X position based on text-anchor
    if text_anchor == "middle":
        x += w / 2
    elif text_anchor == "end":
        x += w

    # Vertical centering (use element height center)
    y += h / 2

    return svg.Text(
        x=x,
        y=y,
        text=placeholder,
        fill=color,
        font_family=DEFAULT_MONO_FONT,
        font_size=DEFAULT_FONT_SIZE,
        text_anchor=text_anchor,
        dominant_baseline="middle",
        class_=["data-placeholder"],
        id=dl.name,
    )
