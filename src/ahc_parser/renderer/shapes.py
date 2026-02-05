"""Shape element renderers for SVG output.

Renderers for primitive shape elements: Rectangle, RoundedRectangle,
Line, Triangle, and Freeform.
"""

from typing import Union

import svg

from .registry import register_renderer
from .context import RenderContext
from ..models.elements import Rectangle, RoundedRectangle


def _resolve_stroke_width(
    thickness: Union[int, str, None], ctx: RenderContext
) -> float:
    """
    Resolve stroke width to pixels.

    Args:
        thickness: Line thickness in EMU, reference string, or None
        ctx: Render context for conversion and warnings

    Returns:
        Stroke width in pixels (defaults to 1.0)
    """
    if thickness is None:
        return 1.0
    if isinstance(thickness, int):
        return ctx.to_pixels(thickness)
    if isinstance(thickness, str):
        ctx.warnings.append(f"Unresolved thickness reference: {thickness}")
        return 1.0
    return 1.0


@register_renderer("Rectangle")
def render_rectangle(rect: Rectangle, ctx: RenderContext) -> svg.Element:
    """
    Render Rectangle element to SVG rect.

    Args:
        rect: Rectangle element to render
        ctx: Render context with coordinate conversion

    Returns:
        SVG Rect element
    """
    x, y = ctx.to_position(rect.x, rect.y)
    w = ctx.to_pixels(rect.width)
    h = ctx.to_pixels(rect.height)

    fill = ctx.resolve_color(rect.fill_color, "none")
    stroke = ctx.resolve_color(rect.line_color, "none")
    stroke_width = _resolve_stroke_width(rect.line_thickness, ctx)

    return svg.Rect(
        x=x,
        y=y,
        width=w,
        height=h,
        fill=fill,
        stroke=stroke,
        stroke_width=stroke_width,
        id=rect.name,
    )


@register_renderer("RoundedRectangle")
def render_rounded_rectangle(
    rr: RoundedRectangle, ctx: RenderContext
) -> svg.Element:
    """
    Render RoundedRectangle element to SVG rect with corner radius.

    Args:
        rr: RoundedRectangle element to render
        ctx: Render context with coordinate conversion

    Returns:
        SVG Rect element with rx/ry corner radius
    """
    x, y = ctx.to_position(rr.x, rr.y)
    w = ctx.to_pixels(rr.width)
    h = ctx.to_pixels(rr.height)

    fill = ctx.resolve_color(rr.fill_color, "none")
    stroke = ctx.resolve_color(rr.line_color, "none")
    stroke_width = _resolve_stroke_width(rr.line_thickness, ctx)

    rx = ctx.to_pixels(rr.corner_radius_x)
    ry = ctx.to_pixels(rr.corner_radius_y)

    return svg.Rect(
        x=x,
        y=y,
        width=w,
        height=h,
        fill=fill,
        stroke=stroke,
        stroke_width=stroke_width,
        rx=rx,
        ry=ry,
        id=rr.name,
    )
