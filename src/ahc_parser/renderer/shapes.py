"""Shape element renderers for SVG output.

Renderers for primitive shape elements: Rectangle, RoundedRectangle,
Line, Triangle, and Freeform.
"""

from typing import Union

import svg

from .registry import register_renderer
from .context import RenderContext
from ..models.elements import Rectangle, RoundedRectangle, Line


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


@register_renderer("Line")
def render_line(line: Line, ctx: RenderContext) -> svg.Element:
    """
    Render Line element to SVG.

    Lines can be defined two ways:
    1. segment_points - list of (x, y) coordinates relative to element position
    2. x2/y2 - endpoint offset relative to element position

    For segment_points, renders as Polyline with transform.
    For x2/y2, renders as simple Line element.

    Args:
        line: Line element to render
        ctx: Render context with coordinate conversion

    Returns:
        SVG Line or Polyline element
    """
    stroke = ctx.resolve_color(line.line_color, ctx.default_stroke)
    stroke_width = _resolve_stroke_width(line.line_thickness, ctx)

    # Case 1: segment_points has 2+ points - use Polyline
    if line.segment_points and len(line.segment_points) >= 2:
        # Convert segment points to pixels (relative coordinates)
        points = [
            (ctx.to_pixels(px), ctx.to_pixels(py))
            for px, py in line.segment_points
        ]

        # Element position for transform
        x, y = ctx.to_position(line.x, line.y)

        return svg.Polyline(
            points=points,
            fill="none",
            stroke=stroke,
            stroke_width=stroke_width,
            transform=[svg.Translate(x, y)],
            id=line.name,
        )

    # Case 2: Use x2/y2 (relative to x/y)
    x1, y1 = ctx.to_position(line.x, line.y)
    x2 = x1 + ctx.to_pixels(line.x2)
    y2 = y1 + ctx.to_pixels(line.y2)

    return svg.Line(
        x1=x1,
        y1=y1,
        x2=x2,
        y2=y2,
        stroke=stroke,
        stroke_width=stroke_width,
        id=line.name,
    )
