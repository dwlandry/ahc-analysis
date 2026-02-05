"""Container element renderers for SVG output.

Renderers for container elements: Group, Gem, and UnknownElement.
Includes navigation link wrapping for OpenDisplayByName interactions.
"""

from typing import Optional

import svg

from .registry import register_renderer, render_element
from .context import RenderContext
from ..models.containers import Group, Gem, UnknownElement, EmbeddedGem
from ..models.base import BaseElement


def _wrap_with_nav_link(
    content: svg.Element,
    nav_target: str,
    ctx: RenderContext,
) -> svg.Element:
    """
    Wrap SVG content with navigation anchor link.

    If target is available, creates working link to {target}.html.
    If target is missing, creates disabled wrapper with visual indication.

    Args:
        content: SVG element to wrap
        nav_target: Target display name
        ctx: Render context with available_displays for validation

    Returns:
        SVG A element (working link) or G element (disabled link)
    """
    if ctx.is_nav_target_available(nav_target):
        # Working link: target.html (relative, flat output structure)
        href = f"{nav_target}.html"
        return svg.A(
            href=href,
            class_=["nav-link"],
            elements=[content],
        )
    else:
        # Missing target: disabled link with visual indication
        ctx.add_missing_nav_target(nav_target)
        # Use svg.G with nav-disabled class for styling
        # Add data-missing-target attribute for tooltip/debugging
        return svg.G(
            class_=["nav-link", "nav-disabled"],
            data={"missing-target": nav_target},
            elements=[content],
        )


@register_renderer("Group")
def render_group(group: Group, ctx: RenderContext) -> svg.Element:
    """
    Render Group container with positioned children.

    Groups create SVG g elements with translate transform.
    Children are rendered in document order (first = bottom, last = top for z-order).
    Child context carries accumulated offset for proper nesting.

    If the group has a nav_target (from OpenDisplayByName interaction),
    the result is wrapped in an anchor link.

    Args:
        group: Group element to render
        ctx: Render context with coordinate conversion

    Returns:
        SVG G element containing rendered children, optionally wrapped in nav link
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

    result = svg.G(
        id=group.name,
        transform=[svg.Translate(x, y)],
        elements=children,
    )

    # Wrap with navigation link if nav_target is set
    if group.nav_target:
        result = _wrap_with_nav_link(result, group.nav_target, ctx)

    return result


@register_renderer("EmbeddedGem")
def render_embedded_gem(gem: EmbeddedGem, ctx: RenderContext) -> svg.Element:
    """
    Render EmbeddedGem by rendering its inline children.

    Similar to Group but for inline component definitions.
    Children are rendered in document order with accumulated offset.

    Args:
        gem: EmbeddedGem element to render
        ctx: Render context with coordinate conversion

    Returns:
        SVG G element containing rendered children
    """
    x = ctx.to_pixels(gem.x)
    y = ctx.to_pixels(gem.y)

    # Create child context with accumulated offset
    child_ctx = ctx.child_context(gem.x, gem.y)

    # Render children in document order
    children = []
    for child in gem.children:
        rendered = render_element(child, child_ctx)
        if rendered is not None:
            children.append(rendered)

    return svg.G(
        id=gem.name,
        class_=["embedded-gem"],
        transform=[svg.Translate(x, y)],
        elements=children,
    )


def _render_gem_placeholder(
    gem: Gem,
    ctx: RenderContext,
    label: str,
    reason: str = ""
) -> svg.Element:
    """
    Render a placeholder for an unresolved Gem.

    Uses same visual style as UnknownElement (dashed red border).

    Args:
        gem: Gem element to render placeholder for
        ctx: Render context
        label: Primary label text
        reason: Optional reason (appended to label if provided)

    Returns:
        SVG G element with placeholder rectangle and label
    """
    x, y = ctx.to_position(gem.x, gem.y)
    w = ctx.to_pixels(gem.width) if gem.width else 100
    h = ctx.to_pixels(gem.height) if gem.height else 50

    display_label = f"[Gem: {label}]"
    if reason:
        display_label = f"[Gem: {label} - {reason}]"

    return svg.G(
        id=gem.name,
        class_=["unresolved-gem"],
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
                text=display_label,
                fill="#ff0000",
                font_size=10,
                text_anchor="middle",
                dominant_baseline="middle",
            ),
        ],
    )


@register_renderer("Gem")
def render_gem(gem: Gem, ctx: RenderContext) -> svg.Element:
    """
    Render Gem element by resolving its definition.

    If GemResolver is available, attempts to resolve the definition
    and render the contained elements. Otherwise, renders a placeholder.

    Resolution handles:
    - Missing resolver: placeholder with warning
    - Circular references: placeholder with cycle info
    - Depth limit: placeholder with depth info
    - Not found: placeholder with "not found" message
    - Success: rendered content in translated group

    If the gem has a nav_target (from OpenDisplayByName interaction),
    the result is wrapped in an anchor link.

    Args:
        gem: Gem element to render
        ctx: Render context with optional gem_resolver

    Returns:
        SVG element (G group with children or placeholder), optionally wrapped in nav link
    """
    definition = gem.definition or "undefined"

    # No resolver available - render placeholder
    if ctx.gem_resolver is None:
        ctx.warnings.append(f"No GemResolver available for Gem: {definition}")
        result = _render_gem_placeholder(gem, ctx, definition, "no resolver")
        if gem.nav_target:
            result = _wrap_with_nav_link(result, gem.nav_target, ctx)
        return result

    # Get resolution context for cycle/depth tracking
    res_ctx = ctx.get_resolution_context()

    # Check if we can resolve (cycle/depth check)
    can_resolve, reason = res_ctx.can_resolve(definition)
    if not can_resolve:
        ctx.warnings.append(f"Cannot resolve Gem {definition}: {reason}")
        result = _render_gem_placeholder(gem, ctx, definition, reason)
        if gem.nav_target:
            result = _wrap_with_nav_link(result, gem.nav_target, ctx)
        return result

    # Push definition to stack and resolve
    child_res_ctx = res_ctx.push(definition)
    resolved = ctx.gem_resolver.resolve(definition, child_res_ctx)

    if resolved is None:
        ctx.warnings.append(f"Gem not found: {definition}")
        result = _render_gem_placeholder(gem, ctx, definition, "not found")
        if gem.nav_target:
            result = _wrap_with_nav_link(result, gem.nav_target, ctx)
        return result

    # Create child context with gem's position and propagated resolution context
    child_ctx = ctx.child_context(gem.x, gem.y)
    child_ctx.resolution_context = child_res_ctx

    # Render resolved elements
    children = []
    for elem in resolved.elements:
        rendered = render_element(elem, child_ctx)
        if rendered is not None:
            children.append(rendered)

    # Position the group at gem coordinates
    x = ctx.to_pixels(gem.x)
    y = ctx.to_pixels(gem.y)

    result = svg.G(
        id=gem.name or f"gem-{definition.replace('.', '-')}",
        class_=["gem-instance"],
        transform=[svg.Translate(x, y)],
        elements=children,
    )

    # Wrap with navigation link if nav_target is set
    if gem.nav_target:
        result = _wrap_with_nav_link(result, gem.nav_target, ctx)

    return result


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
