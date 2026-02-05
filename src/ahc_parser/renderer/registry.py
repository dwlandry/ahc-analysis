"""Renderer registry for element dispatch."""

from typing import Callable, Dict, List, Optional, TYPE_CHECKING

import svg

if TYPE_CHECKING:
    from ..models.base import BaseElement
    from .context import RenderContext

# Type alias for renderer handlers
RenderHandler = Callable[["BaseElement", "RenderContext"], Optional[svg.Element]]

# Registry mapping element type to handler
_renderers: Dict[str, RenderHandler] = {}


def register_renderer(element_type: str) -> Callable[[RenderHandler], RenderHandler]:
    """
    Decorator to register element renderers.

    Usage:
        @register_renderer("Rectangle")
        def render_rectangle(rect: Rectangle, ctx: RenderContext) -> svg.Element:
            ...

    Args:
        element_type: Element type string to match (e.g., "Rectangle", "Line")

    Returns:
        Decorator function
    """

    def decorator(handler: RenderHandler) -> RenderHandler:
        _renderers[element_type] = handler
        return handler

    return decorator


def render_element(
    element: "BaseElement", ctx: "RenderContext"
) -> Optional[svg.Element]:
    """
    Render any element using registered handler.

    Dispatches to the appropriate renderer based on element.element_type.
    If no handler is registered, renders an unknown element placeholder.

    Args:
        element: Element to render
        ctx: Render context with coordinate conversion and state

    Returns:
        SVG element or None if element should not be rendered
    """
    handler = _renderers.get(element.element_type)
    if handler:
        return handler(element, ctx)

    # Unknown element - render placeholder
    return _render_unknown(element, ctx)


def _render_unknown(element: "BaseElement", ctx: "RenderContext") -> svg.Element:
    """
    Render unknown element as dashed rectangle with label.

    Args:
        element: Unknown element to render
        ctx: Render context

    Returns:
        SVG group with placeholder rectangle and label
    """
    from .context import RenderContext

    x, y = ctx.to_position(element.x, element.y)
    w = ctx.to_pixels(element.width) if element.width else 50
    h = ctx.to_pixels(element.height) if element.height else 50

    ctx.warnings.append(f"Unknown element type: {element.element_type}")

    return svg.G(
        id=element.name,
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
                text=f"[{element.element_type}]",
                fill="#ff0000",
                font_size=10,
                text_anchor="middle",
                dominant_baseline="middle",
            ),
        ],
    )


def get_registered_renderers() -> List[str]:
    """
    Get list of registered renderer element types.

    Useful for debugging and introspection.

    Returns:
        List of element type strings that have registered handlers
    """
    return list(_renderers.keys())
