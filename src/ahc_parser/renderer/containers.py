"""Container element renderers for SVG output.

Renderers for container elements: Group and UnknownElement.
"""

import svg

from .registry import register_renderer, render_element
from .context import RenderContext
from ..models.containers import Group, UnknownElement
from ..models.base import BaseElement


@register_renderer("Group")
def render_group(group: Group, ctx: RenderContext) -> svg.Element:
    """
    Render Group container with positioned children.

    Groups create SVG g elements with translate transform.
    Children are rendered in document order (first = bottom, last = top for z-order).
    Child context carries accumulated offset for proper nesting.

    Args:
        group: Group element to render
        ctx: Render context with coordinate conversion

    Returns:
        SVG G element containing rendered children
    """
    # Get position for transform
    x = ctx.to_pixels(group.x)
    y = ctx.to_pixels(group.y)

    # Create child context with accumulated offset
    child_ctx = ctx.child_context(group.x, group.y)

    # Render children in document order (z-order: first = bottom)
    children = []
    for child in group.children:
        rendered = render_element(child, child_ctx)
        if rendered is not None:
            children.append(rendered)

    return svg.G(
        id=group.name,
        transform=[svg.Translate(x, y)],
        elements=children,
    )


@register_renderer("Unknown")
def render_unknown(elem: UnknownElement, ctx: RenderContext) -> svg.Element:
    """
    Render UnknownElement as dashed placeholder rectangle.

    Makes unknown/unrecognized elements visible without breaking render.
    Displays element name and original tag for debugging.

    Args:
        elem: UnknownElement to render
        ctx: Render context with coordinate conversion

    Returns:
        SVG G element with placeholder rectangle and label
    """
    x, y = ctx.to_position(elem.x, elem.y)
    w = ctx.to_pixels(elem.width) if elem.width else 50
    h = ctx.to_pixels(elem.height) if elem.height else 50

    # Label shows original XML tag name
    label = f"[{elem.original_tag}]" if elem.original_tag else "[Unknown]"

    return svg.G(
        id=elem.name,
        class_=["unresolved-element"],
        elements=[
            svg.Rect(
                x=x,
                y=y,
                width=w,
                height=h,
                fill="rgba(255, 0, 0, 0.1)",
                stroke="#ff0000",
                stroke_width=1,
                stroke_dasharray="5 5",
            ),
            svg.Text(
                x=x + w / 2,
                y=y + h / 2,
                text=label,
                fill="#ff0000",
                font_size=10,
                text_anchor="middle",
                dominant_baseline="middle",
            ),
        ],
    )


def render_unknown_fallback(elem: BaseElement, ctx: RenderContext) -> svg.Element:
    """
    Render unregistered element type as fallback placeholder.

    Similar to render_unknown but for elements that have a known type
    but no registered renderer.

    Args:
        elem: Any BaseElement with unregistered type
        ctx: Render context with coordinate conversion

    Returns:
        SVG G element with placeholder rectangle and label
    """
    x, y = ctx.to_position(elem.x, elem.y)
    w = ctx.to_pixels(elem.width) if elem.width else 50
    h = ctx.to_pixels(elem.height) if elem.height else 50

    label = f"[{elem.element_type}]"

    ctx.warnings.append(f"No renderer for element type: {elem.element_type}")

    return svg.G(
        id=elem.name,
        class_=["unresolved-element"],
        elements=[
            svg.Rect(
                x=x,
                y=y,
                width=w,
                height=h,
                fill="rgba(255, 0, 0, 0.1)",
                stroke="#ff0000",
                stroke_width=1,
                stroke_dasharray="5 5",
            ),
            svg.Text(
                x=x + w / 2,
                y=y + h / 2,
                text=label,
                fill="#ff0000",
                font_size=10,
                text_anchor="middle",
                dominant_baseline="middle",
            ),
        ],
    )
