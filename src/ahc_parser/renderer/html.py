"""HTML5 output generation with embedded SVG.

Generates self-contained HTML5 files with inline SVG for browser viewing.
Supports optional database-backed rendering with manifest output for
tracking resolved and unresolved dependencies.
"""

from pathlib import Path
from typing import Optional, Union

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
from ..resolver import (
    DatabaseSession,
    SessionCache,
    StyleResolver,
    GemResolver,
    ResolutionContext,
    DependencyManifest,
    DirectoryResolver,
    DirectoryGemResolver,
    DirectoryStyleResolver,
)
from ..converters.colors import ColorValue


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
        /* Navigation links */
        .nav-link {
            cursor: pointer;
        }
        .nav-link:hover {
            opacity: 0.85;
        }
        a.nav-link {
            text-decoration: none;
        }
        /* Disabled navigation (missing target) */
        .nav-disabled {
            cursor: not-allowed;
            opacity: 0.5;
        }
        .nav-disabled:hover {
            opacity: 0.6;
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


def render_display_with_resolution(
    display: Display,
    output_path: Union[str, Path],
    db_path: Optional[str] = None,
) -> DependencyManifest:
    """
    Render Display to HTML with database-backed component resolution.

    Creates HTML file with embedded SVG and a companion JSON manifest
    documenting resolved and unresolved dependencies.

    Args:
        display: Display document to render
        output_path: Path to write HTML file
        db_path: Path to AHC database for component resolution (optional)

    Returns:
        DependencyManifest with resolution outcomes
    """
    output_path = Path(output_path)
    display_name = display.title or display.name or "Display"

    # Create manifest for tracking
    manifest = DependencyManifest(display=display_name)

    # Create render context
    if db_path is not None:
        # Full resolution with database
        with DatabaseSession(db_path) as db:
            cache = SessionCache()
            style_resolver = StyleResolver(db, cache)
            gem_resolver = GemResolver(db, cache)
            res_ctx = ResolutionContext()

            ctx = RenderContext(
                gem_resolver=gem_resolver,
                style_resolver=style_resolver,
                resolution_context=res_ctx,
            )

            # Render display to SVG
            svg_element = render_display_to_svg(display, ctx)
            svg_content = str(svg_element)

            # Copy warnings from render context and resolution context
            for warning in ctx.warnings:
                manifest.add_warning(warning)
            for warning in res_ctx.warnings:
                manifest.add_warning(warning)

            # Extract resolved/unresolved from cache inspection
            _populate_manifest_from_cache(manifest, cache, ctx.warnings)
    else:
        # No database - basic rendering
        ctx = RenderContext()
        manifest.add_warning("No database provided - Gem resolution disabled")

        # Render display to SVG
        svg_element = render_display_to_svg(display, ctx)
        svg_content = str(svg_element)

        # Copy warnings
        for warning in ctx.warnings:
            manifest.add_warning(warning)

    # Generate HTML using Jinja2 template
    template = Template(HTML_TEMPLATE)
    html = template.render(
        title=display_name,
        svg_content=svg_content,
        bg_color=DEFAULT_BG_COLOR,
        accent_color=DEFAULT_ACCENT_COLOR,
        text_color=DEFAULT_TEXT_COLOR,
        data_color=DEFAULT_DATA_COLOR,
        font_family=DEFAULT_FONT_FAMILY,
        mono_font=DEFAULT_MONO_FONT,
    )

    # Write HTML output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")

    # Write manifest JSON alongside HTML
    manifest_path = output_path.parent / f"{output_path.stem}_manifest.json"
    manifest.write(manifest_path)

    return manifest


def _populate_manifest_from_cache(
    manifest: DependencyManifest,
    cache: SessionCache,
    warnings: list[str]
) -> None:
    """
    Populate manifest resolved/unresolved from cache and warnings.

    Analyzes the session cache to identify what was successfully resolved,
    and parses warnings to identify unresolved items.

    Args:
        manifest: Manifest to populate
        cache: Session cache with resolved items
        warnings: List of warnings to parse for unresolved items
    """
    # Cache inspection: styles are stored when successfully resolved
    # The cache stores reference -> value, so keys are resolved refs
    if hasattr(cache, '_styles'):
        for ref in cache._styles.keys():
            manifest.add_resolved_style(ref)

    # Cache inspection: gems are stored when successfully retrieved
    if hasattr(cache, '_gems'):
        for definition in cache._gems.keys():
            # Skip resolved: prefix keys (internal tracking)
            if not definition.startswith('resolved:'):
                manifest.add_resolved_gem(definition)

    # Parse warnings for unresolved items
    for warning in warnings:
        # Pattern: "Unresolved color reference: GL.Library.XXX"
        if "Unresolved color reference:" in warning:
            ref = warning.split("Unresolved color reference:")[-1].strip()
            manifest.add_unresolved_style(ref, "not found in database")
        # Pattern: "Circular reference: X -> Y -> Z"
        elif "Circular reference:" in warning:
            # Extract the last gem in the chain
            path = warning.split("Circular reference:")[-1].strip()
            gems = [g.strip() for g in path.split("->")]
            if gems:
                manifest.add_unresolved_gem(gems[-1], f"circular reference: {path}")
        # Pattern: "Depth limit exceeded at X"
        elif "Depth limit exceeded at" in warning:
            gem = warning.split("Depth limit exceeded at")[-1].strip()
            manifest.add_unresolved_gem(gem, "depth limit exceeded")


def render_display_with_directory(
    display: Display,
    output_path: Union[str, Path],
    directory: Union[str, Path],
) -> DependencyManifest:
    """
    Render Display to HTML with directory-based component resolution.

    Uses loose .ahc files from the specified directory to resolve
    Gem definitions and StandardValue styles.

    Args:
        display: Display document to render
        output_path: Path to write HTML file
        directory: Directory containing .gc.ahc and .sv.ahc files

    Returns:
        DependencyManifest with resolution outcomes
    """
    output_path = Path(output_path)
    directory = Path(directory)
    display_name = display.title or display.name or "Display"

    # Create manifest for tracking
    manifest = DependencyManifest(display=display_name)

    # Create directory resolver infrastructure
    cache = SessionCache()
    dir_resolver = DirectoryResolver(directory)
    style_resolver = DirectoryStyleResolver(dir_resolver, cache)
    gem_resolver = DirectoryGemResolver(dir_resolver, cache)
    res_ctx = ResolutionContext()

    ctx = RenderContext(
        gem_resolver=gem_resolver,
        style_resolver=style_resolver,
        resolution_context=res_ctx,
        directory_resolver=dir_resolver,
    )

    # Render display to SVG
    svg_element = render_display_to_svg(display, ctx)
    svg_content = str(svg_element)

    # Resolve background color
    bg_color = DEFAULT_BG_COLOR
    if display.background_color:
        resolved_bg = style_resolver.resolve(display.background_color)
        if resolved_bg is not None:
            if isinstance(resolved_bg, ColorValue):
                bg_color = resolved_bg.to_css_rgba()
            elif isinstance(resolved_bg, str):
                bg_color = resolved_bg

    # Copy warnings
    for warning in ctx.warnings:
        manifest.add_warning(warning)
    for warning in res_ctx.warnings:
        manifest.add_warning(warning)

    # Populate manifest from cache
    _populate_manifest_from_cache(manifest, cache, ctx.warnings)

    # Generate HTML using Jinja2 template
    template = Template(HTML_TEMPLATE)
    html = template.render(
        title=display_name,
        svg_content=svg_content,
        bg_color=bg_color,
        accent_color=DEFAULT_ACCENT_COLOR,
        text_color=DEFAULT_TEXT_COLOR,
        data_color=DEFAULT_DATA_COLOR,
        font_family=DEFAULT_FONT_FAMILY,
        mono_font=DEFAULT_MONO_FONT,
    )

    # Write HTML output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")

    # Write manifest JSON alongside HTML
    manifest_path = output_path.parent / f"{output_path.stem}_manifest.json"
    manifest.write(manifest_path)

    return manifest
