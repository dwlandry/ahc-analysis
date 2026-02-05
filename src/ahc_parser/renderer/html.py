"""HTML5 output generation with embedded SVG.

Generates self-contained HTML5 files with inline SVG for browser viewing.
"""

from pathlib import Path
from typing import Union

import svg
from jinja2 import Template

from .context import RenderContext
from .registry import render_element
from .styles import (
    DEFAULT_BG_COLOR,
    DEFAULT_ACCENT_COLOR,
    DEFAULT_TEXT_COLOR,
    DEFAULT_DATA_COLOR,
    DEFAULT_FONT_FAMILY,
    DEFAULT_MONO_FONT,
)
from ..models.documents import Display


# HTML5 template with industrial HMI styling
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }}</title>
    <style>
        :root {
            --bg-color: {{ bg_color }};
            --accent-color: {{ accent_color }};
            --text-color: {{ text_color }};
            --data-color: {{ data_color }};
        }
        * {
            box-sizing: border-box;
        }
        body {
            margin: 0;
            padding: 20px;
            background-color: var(--bg-color);
            font-family: {{ font_family }};
            color: var(--text-color);
            min-height: 100vh;
        }
        .display-container {
            background-color: var(--accent-color);
            border-radius: 8px;
            padding: 16px;
            display: inline-block;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        }
        .display-title {
            color: var(--text-color);
            font-size: 18px;
            margin-bottom: 12px;
            font-weight: 600;
        }
        svg {
            display: block;
        }
        .data-placeholder {
            font-family: {{ mono_font }};
            fill: var(--data-color);
        }
        .unresolved-element rect {
            fill: rgba(255, 0, 0, 0.1);
            stroke: #ff0000;
            stroke-dasharray: 5 5;
        }
        .unresolved-element text {
            fill: #ff0000;
        }
    </style>
</head>
<body>
    <div class="display-container">
        <div class="display-title">{{ title }}</div>
        {{ svg_content }}
    </div>
</body>
</html>
"""


def _calculate_bounding_box(display: Display, ctx: RenderContext) -> tuple[float, float]:
    """
    Calculate bounding box from contained elements.

    Returns (width, height) in pixels encompassing all elements.
    """
    max_x = 0.0
    max_y = 0.0

    for elem in display.contained_elements:
        # Get element bounds
        elem_right = ctx.to_pixels(elem.x + elem.width)
        elem_bottom = ctx.to_pixels(elem.y + elem.height)
        max_x = max(max_x, elem_right)
        max_y = max(max_y, elem_bottom)

    # Add small padding
    return max_x + 10, max_y + 10


def render_display_to_svg(display: Display, ctx: RenderContext) -> svg.SVG:
    """
    Render Display document to SVG element tree.

    Args:
        display: Display document to render
        ctx: Render context with coordinate conversion

    Returns:
        SVG root element containing all rendered children
    """
    # Calculate viewport dimensions in pixels
    # If display has explicit dimensions, use them; otherwise calculate from elements
    if display.width > 0 and display.height > 0:
        width = ctx.to_pixels(display.width)
        height = ctx.to_pixels(display.height)
    else:
        width, height = _calculate_bounding_box(display, ctx)

    # Render all contained elements in document order (z-order: first = bottom)
    elements = []
    for child in display.contained_elements:
        rendered = render_element(child, ctx)
        if rendered is not None:
            elements.append(rendered)

    return svg.SVG(
        width=width,
        height=height,
        viewBox=svg.ViewBoxSpec(0, 0, width, height),
        elements=elements,
    )


def render_display_to_html(
    display: Display,
    output_path: Union[str, Path],
) -> list[str]:
    """
    Render Display to self-contained HTML5 file.

    Creates a single HTML file with embedded SVG and CSS.
    No external dependencies required.

    Args:
        display: Display document to render
        output_path: Path to write HTML file

    Returns:
        List of warnings encountered during rendering
    """
    ctx = RenderContext()

    # Render display to SVG
    svg_element = render_display_to_svg(display, ctx)
    svg_content = str(svg_element)

    # Generate HTML using Jinja2 template
    template = Template(HTML_TEMPLATE)
    html = template.render(
        title=display.title or display.name or "Display",
        svg_content=svg_content,
        bg_color=DEFAULT_BG_COLOR,
        accent_color=DEFAULT_ACCENT_COLOR,
        text_color=DEFAULT_TEXT_COLOR,
        data_color=DEFAULT_DATA_COLOR,
        font_family=DEFAULT_FONT_FAMILY,
        mono_font=DEFAULT_MONO_FONT,
    )

    # Write output file
    output_path = Path(output_path)
    output_path.write_text(html, encoding="utf-8")

    return ctx.warnings


def render_to_string(display: Display) -> tuple[str, list[str]]:
    """
    Render Display to HTML string.

    Same as render_display_to_html but returns string instead of writing file.
    Useful for testing and programmatic use.

    Args:
        display: Display document to render

    Returns:
        Tuple of (HTML string, list of warnings)
    """
    ctx = RenderContext()

    # Render display to SVG
    svg_element = render_display_to_svg(display, ctx)
    svg_content = str(svg_element)

    # Generate HTML using Jinja2 template
    template = Template(HTML_TEMPLATE)
    html = template.render(
        title=display.title or display.name or "Display",
        svg_content=svg_content,
        bg_color=DEFAULT_BG_COLOR,
        accent_color=DEFAULT_ACCENT_COLOR,
        text_color=DEFAULT_TEXT_COLOR,
        data_color=DEFAULT_DATA_COLOR,
        font_family=DEFAULT_FONT_FAMILY,
        mono_font=DEFAULT_MONO_FONT,
    )

    return html, ctx.warnings
