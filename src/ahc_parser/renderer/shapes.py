"""Shape element renderers for SVG output.

Renderers for primitive shape elements: Rectangle, RoundedRectangle,
Line, Triangle, and Freeform.
"""

from typing import Union

import svg

from .registry import register_renderer
from .context import RenderContext
from ..models.elements import Rectangle, RoundedRectangle, Line, Triangle, Freeform, Connector, Ellipse, Button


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


@register_renderer("Triangle")
def render_triangle(tri: Triangle, ctx: RenderContext) -> svg.Element:
    """
    Render Triangle element to SVG polygon.

    Default orientation is upward-pointing triangle within bounding box:
    - top_center: (x + w/2, y)
    - bottom_left: (x, y + h)
    - bottom_right: (x + w, y + h)

    Args:
        tri: Triangle element to render
        ctx: Render context with coordinate conversion

    Returns:
        SVG Polygon element with three vertices
    """
    x, y = ctx.to_position(tri.x, tri.y)
    w = ctx.to_pixels(tri.width)
    h = ctx.to_pixels(tri.height)

    fill = ctx.resolve_color(tri.fill_color, "none")
    stroke = ctx.resolve_color(tri.line_color, "none")
    stroke_width = _resolve_stroke_width(tri.line_thickness, ctx)

    # Upward-pointing triangle vertices
    points = [
        (x + w / 2, y),      # top center
        (x, y + h),          # bottom left
        (x + w, y + h),      # bottom right
    ]

    return svg.Polygon(
        points=points,
        fill=fill,
        stroke=stroke,
        stroke_width=stroke_width,
        id=tri.name,
    )


@register_renderer("Freeform")
def render_freeform(ff: Freeform, ctx: RenderContext) -> svg.Element:
    """
    Render Freeform element to SVG path.

    Segment points are relative to element position. The path is built
    using MoveTo for the first point and LineTo for subsequent points.
    If is_closed is True, adds ClosePath at the end.

    Args:
        ff: Freeform element to render
        ctx: Render context with coordinate conversion

    Returns:
        SVG Path element, or empty Group if no segment points
    """
    # Handle empty segment points gracefully
    if not ff.segment_points:
        return svg.G(id=ff.name)

    fill = ctx.resolve_color(ff.fill_color, "none")
    stroke = ctx.resolve_color(ff.line_color, ctx.default_stroke)
    stroke_width = _resolve_stroke_width(ff.line_thickness, ctx)

    # Build path commands from segment points (relative coordinates)
    path_commands = []

    # First point - MoveTo
    first_x, first_y = ff.segment_points[0]
    path_commands.append(svg.MoveTo(ctx.to_pixels(first_x), ctx.to_pixels(first_y)))

    # Subsequent points - LineTo
    for px, py in ff.segment_points[1:]:
        path_commands.append(svg.LineTo(ctx.to_pixels(px), ctx.to_pixels(py)))

    # Close path if needed
    if ff.is_closed:
        path_commands.append(svg.ClosePath())

    # Element position for transform
    x, y = ctx.to_position(ff.x, ff.y)

    return svg.Path(
        d=path_commands,
        fill=fill,
        stroke=stroke,
        stroke_width=stroke_width,
        transform=[svg.Translate(x, y)],
        id=ff.name,
    )


@register_renderer("Connector")
def render_connector(conn: Connector, ctx: RenderContext) -> svg.Element:
    """
    Render Connector as polyline with transform.

    Connectors are pipe routing elements that use segment_points
    for defining the path. Very similar to Line with segments.

    Args:
        conn: Connector element to render
        ctx: Render context with coordinate conversion

    Returns:
        SVG Polyline element, or empty Group if no segment points
    """
    stroke = ctx.resolve_color(conn.line_color, ctx.default_stroke)
    stroke_width = _resolve_stroke_width(conn.line_thickness, ctx)

    if not conn.segment_points:
        return svg.G(id=conn.name)  # Empty connector

    points = [
        (ctx.to_pixels(px), ctx.to_pixels(py))
        for px, py in conn.segment_points
    ]

    x, y = ctx.to_position(conn.x, conn.y)

    return svg.Polyline(
        points=points,
        fill="none",
        stroke=stroke,
        stroke_width=stroke_width,
        transform=[svg.Translate(x, y)],
        id=conn.name,
    )


@register_renderer("Ellipse")
def render_ellipse(ell: Ellipse, ctx: RenderContext) -> svg.Element:
    """
    Render Ellipse as SVG ellipse (corner+dimensions -> center+radii).

    AHC stores ellipse as corner position + width/height (like a rect).
    SVG <ellipse> expects center (cx, cy) and radii (rx, ry).

    Args:
        ell: Ellipse element to render
        ctx: Render context with coordinate conversion

    Returns:
        SVG Ellipse element
    """
    x, y = ctx.to_position(ell.x, ell.y)
    w = ctx.to_pixels(ell.width)
    h = ctx.to_pixels(ell.height)

    # Convert corner+dimensions to center+radii
    cx = x + w / 2
    cy = y + h / 2
    rx = w / 2
    ry = h / 2

    fill = ctx.resolve_color(ell.fill_color, "none")
    stroke = ctx.resolve_color(ell.line_color, "none")
    stroke_width = _resolve_stroke_width(ell.line_thickness, ctx)

    return svg.Ellipse(
        cx=cx, cy=cy, rx=rx, ry=ry,
        fill=fill, stroke=stroke, stroke_width=stroke_width,
        id=ell.name,
    )


@register_renderer("Button")
def render_button(btn: Button, ctx: RenderContext) -> svg.Element:
    """
    Render Button as rectangle with centered label text.

    Buttons are UI elements with fill, stroke, and optional label.
    Uses sensible defaults if dimensions are 0 (GL.* reference case).

    Args:
        btn: Button element to render
        ctx: Render context with coordinate conversion

    Returns:
        SVG G element containing rect and optional text
    """
    x, y = ctx.to_position(btn.x, btn.y)

    # Use defaults if dimensions are 0 (GL.* reference case)
    w = ctx.to_pixels(btn.width) if btn.width else 80
    h = ctx.to_pixels(btn.height) if btn.height else 24

    fill = ctx.resolve_color(btn.fill_color, "#4a5568")  # Gray default
    stroke = ctx.resolve_color(btn.line_color, "none")
    stroke_width = _resolve_stroke_width(btn.line_thickness, ctx)
    text_color = ctx.resolve_color(btn.foreground, "#ffffff")

    elements = [
        svg.Rect(
            x=x, y=y, width=w, height=h,
            fill=fill, stroke=stroke, stroke_width=stroke_width,
            rx=3, ry=3,  # Slight rounding for button appearance
        )
    ]

    # Add label text if present and not a reference
    if btn.label and not btn.label.startswith("GL."):
        elements.append(svg.Text(
            x=x + w / 2,
            y=y + h / 2,
            text=btn.label,
            fill=text_color,
            font_size=12,
            text_anchor="middle",
            dominant_baseline="middle",
        ))

    return svg.G(
        id=btn.name,
        class_=["button"],
        elements=elements,
    )