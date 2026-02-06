"""Batch processing for AHC file conversion.

Handles multiple file conversion with progress tracking,
shared database session for efficiency, and error handling.
"""

from pathlib import Path
from typing import Optional, List, Tuple
from dataclasses import dataclass

import click

from ..parser import parse_ahc_file
from ..renderer.html import render_display_to_svg, HTML_TEMPLATE
from ..renderer.context import RenderContext
from ..converters.colors import ColorValue
from ..resolver import (
    DatabaseSession,
    SessionCache,
    StyleResolver,
    GemResolver,
    ResolutionContext,
    DirectoryResolver,
    DirectoryGemResolver,
    DirectoryStyleResolver,
)

from jinja2 import Template


# AHC file type suffixes that should be stripped from display names
_AHC_TYPE_SUFFIXES = {'.di', '.gc', '.sv', '.lot', '.cd'}


def _get_display_name(file_path: Path) -> str:
    """
    Extract display name from AHC file path.

    AHC files have type suffixes before .ahc extension:
    - .di.ahc = Display
    - .gc.ahc = Gem Composition
    - .sv.ahc = Standard Value
    - .lot.ahc = Layout Template
    - .cd.ahc = Class Display

    The display name is the stem without the type suffix.
    E.g., BLEND03_CONTROL.di.ahc -> BLEND03_CONTROL

    Args:
        file_path: Path to AHC file

    Returns:
        Display name without type suffix
    """
    stem = file_path.stem  # e.g., "BLEND03_CONTROL.di"
    for suffix in _AHC_TYPE_SUFFIXES:
        if stem.lower().endswith(suffix):
            return stem[:-len(suffix)]
    return stem  # No recognized suffix, return as-is


@dataclass
class BatchResult:
    """Result of batch processing."""
    succeeded: List[Path]
    failed: List[Tuple[Path, str]]  # (path, error message)
    total_warnings: int


def process_batch(
    files: List[Path],
    output_dir: Path,
    database: Optional[str],
    verbose: bool,
    quiet: bool,
    source_dirs: Optional[List[Path]] = None,
) -> BatchResult:
    """
    Process multiple AHC files with progress tracking.

    Uses a single database session for all files when database is provided,
    improving performance through connection reuse and shared cache.
    When source directories are available (and no database), uses
    directory-based resolution for gems and styles.

    Args:
        files: List of AHC file paths to convert
        output_dir: Directory for output HTML files
        database: Path to AHC database for resolution (optional)
        verbose: Show per-file details
        quiet: Suppress non-error output
        source_dirs: Directories containing .ahc files for resolution (optional)

    Returns:
        BatchResult with succeeded/failed lists
    """
    succeeded: List[Path] = []
    failed: List[Tuple[Path, str]] = []
    total_warnings = 0

    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    # Collect display names (without type suffixes) for navigation target validation
    available_displays = {_get_display_name(f) for f in files}

    if database:
        # Batch with shared database session
        result = _process_with_database(
            files, output_dir, database, available_displays,
            verbose, quiet, succeeded, failed
        )
        total_warnings = result
    elif source_dirs:
        # Batch with directory-based resolution
        result = _process_with_directory(
            files, output_dir, source_dirs, available_displays,
            verbose, quiet, succeeded, failed
        )
        total_warnings = result
    else:
        # Batch without resolution
        result = _process_without_database(
            files, output_dir, available_displays,
            verbose, quiet, succeeded, failed
        )
        total_warnings = result

    return BatchResult(
        succeeded=succeeded,
        failed=failed,
        total_warnings=total_warnings,
    )


def _process_with_database(
    files: List[Path],
    output_dir: Path,
    database: str,
    available_displays: set,
    verbose: bool,
    quiet: bool,
    succeeded: List[Path],
    failed: List[Tuple[Path, str]],
) -> int:
    """Process files with shared database session."""
    total_warnings = 0

    with DatabaseSession(database) as db:
        cache = SessionCache()
        style_resolver = StyleResolver(db, cache)
        gem_resolver = GemResolver(db, cache)

        # Progress bar (disabled in quiet mode, simplified in verbose mode)
        show_progress = not quiet and not verbose

        if show_progress:
            file_iter = click.progressbar(
                files,
                label='Converting',
                show_pos=True,
            )
        else:
            file_iter = files

        with file_iter if show_progress else _null_context():
            for file_path in (file_iter if show_progress else files):
                try:
                    display_name = _get_display_name(file_path)
                    output_path = output_dir / f"{display_name}.html"
                    warnings = _convert_with_resolution(
                        file_path, output_path,
                        gem_resolver, style_resolver,
                        available_displays,
                    )
                    succeeded.append(file_path)
                    total_warnings += len(warnings)

                    if verbose:
                        click.secho(f"  OK: {file_path.name}", fg='green')
                        for w in warnings[:3]:
                            click.echo(f"      {w}")

                except Exception as e:
                    failed.append((file_path, str(e)))
                    if not quiet:
                        click.secho(f"  FAIL: {file_path.name}: {e}", fg='red', err=True)

    return total_warnings


def _process_with_directory(
    files: List[Path],
    output_dir: Path,
    source_dirs: List[Path],
    available_displays: set,
    verbose: bool,
    quiet: bool,
    succeeded: List[Path],
    failed: List[Tuple[Path, str]],
) -> int:
    """Process files with directory-based resolution."""
    total_warnings = 0

    # Build shared resolver infrastructure from all source directories
    # Use first directory as primary (typically only one)
    cache = SessionCache()
    dir_resolver = DirectoryResolver(source_dirs[0])
    style_resolver = DirectoryStyleResolver(dir_resolver, cache)
    gem_resolver = DirectoryGemResolver(dir_resolver, cache)

    show_progress = not quiet and not verbose

    if show_progress:
        file_iter = click.progressbar(
            files,
            label='Converting',
            show_pos=True,
        )
    else:
        file_iter = files

    with file_iter if show_progress else _null_context():
        for file_path in (file_iter if show_progress else files):
            try:
                display_name = _get_display_name(file_path)
                output_path = output_dir / f"{display_name}.html"
                warnings = _convert_with_directory_resolution(
                    file_path, output_path,
                    gem_resolver, style_resolver, dir_resolver,
                    available_displays,
                )
                succeeded.append(file_path)
                total_warnings += len(warnings)

                if verbose:
                    click.secho(f"  OK: {file_path.name}", fg='green')
                    for w in warnings[:3]:
                        click.echo(f"      {w}")

            except Exception as e:
                failed.append((file_path, str(e)))
                if not quiet:
                    click.secho(f"  FAIL: {file_path.name}: {e}", fg='red', err=True)

    return total_warnings


def _process_without_database(
    files: List[Path],
    output_dir: Path,
    available_displays: set,
    verbose: bool,
    quiet: bool,
    succeeded: List[Path],
    failed: List[Tuple[Path, str]],
) -> int:
    """Process files without database resolution."""
    total_warnings = 0

    show_progress = not quiet and not verbose

    if show_progress:
        file_iter = click.progressbar(
            files,
            label='Converting',
            show_pos=True,
        )
    else:
        file_iter = files

    with file_iter if show_progress else _null_context():
        for file_path in (file_iter if show_progress else files):
            try:
                display_name = _get_display_name(file_path)
                output_path = output_dir / f"{display_name}.html"
                warnings = _convert_basic(file_path, output_path, available_displays)
                succeeded.append(file_path)
                total_warnings += len(warnings)

                if verbose:
                    click.secho(f"  OK: {file_path.name}", fg='green')

            except Exception as e:
                failed.append((file_path, str(e)))
                if not quiet:
                    click.secho(f"  FAIL: {file_path.name}: {e}", fg='red', err=True)

    return total_warnings


def _convert_with_resolution(
    input_path: Path,
    output_path: Path,
    gem_resolver: GemResolver,
    style_resolver: StyleResolver,
    available_displays: set,
) -> List[str]:
    """Convert single file with database resolution."""
    from ..renderer.styles import (
        DEFAULT_BG_COLOR, DEFAULT_ACCENT_COLOR, DEFAULT_TEXT_COLOR,
        DEFAULT_DATA_COLOR, DEFAULT_FONT_FAMILY, DEFAULT_MONO_FONT,
    )

    result = parse_ahc_file(str(input_path))
    if result.document is None:
        raise ValueError("Failed to parse file")

    display = result.document
    display_name = display.title or display.name or "Display"

    # Create context with resolvers and available displays
    res_ctx = ResolutionContext()
    ctx = RenderContext(
        gem_resolver=gem_resolver,
        style_resolver=style_resolver,
        resolution_context=res_ctx,
    )
    ctx.available_displays = available_displays

    # Render to SVG
    svg_element = render_display_to_svg(display, ctx)
    svg_content = str(svg_element)

    # Generate HTML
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

    output_path.write_text(html, encoding='utf-8')

    return ctx.warnings + res_ctx.warnings


def _convert_with_directory_resolution(
    input_path: Path,
    output_path: Path,
    gem_resolver: DirectoryGemResolver,
    style_resolver: DirectoryStyleResolver,
    dir_resolver: DirectoryResolver,
    available_displays: set,
) -> List[str]:
    """Convert single file with directory-based resolution."""
    from ..renderer.styles import (
        DEFAULT_BG_COLOR, DEFAULT_ACCENT_COLOR, DEFAULT_TEXT_COLOR,
        DEFAULT_DATA_COLOR, DEFAULT_FONT_FAMILY, DEFAULT_MONO_FONT,
    )

    result = parse_ahc_file(str(input_path))
    if result.document is None:
        raise ValueError("Failed to parse file")

    display = result.document
    display_name = display.title or display.name or "Display"

    res_ctx = ResolutionContext()
    ctx = RenderContext(
        gem_resolver=gem_resolver,
        style_resolver=style_resolver,
        resolution_context=res_ctx,
        directory_resolver=dir_resolver,
    )
    ctx.available_displays = available_displays

    svg_element = render_display_to_svg(display, ctx)
    svg_content = str(svg_element)

    # Resolve display background color (only Display documents have this)
    bg_color = DEFAULT_BG_COLOR
    if hasattr(display, 'background_color') and display.background_color:
        resolved_bg = style_resolver.resolve(display.background_color)
        if resolved_bg is not None:
            if isinstance(resolved_bg, ColorValue):
                bg_color = resolved_bg.to_css_rgba()
            elif isinstance(resolved_bg, str):
                bg_color = resolved_bg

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

    output_path.write_text(html, encoding='utf-8')

    return ctx.warnings + res_ctx.warnings


def _convert_basic(
    input_path: Path,
    output_path: Path,
    available_displays: set,
) -> List[str]:
    """Convert single file without database resolution."""
    from ..renderer.styles import (
        DEFAULT_BG_COLOR, DEFAULT_ACCENT_COLOR, DEFAULT_TEXT_COLOR,
        DEFAULT_DATA_COLOR, DEFAULT_FONT_FAMILY, DEFAULT_MONO_FONT,
    )

    result = parse_ahc_file(str(input_path))
    if result.document is None:
        raise ValueError("Failed to parse file")

    display = result.document
    display_name = display.title or display.name or "Display"

    ctx = RenderContext()
    ctx.available_displays = available_displays

    svg_element = render_display_to_svg(display, ctx)
    svg_content = str(svg_element)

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

    output_path.write_text(html, encoding='utf-8')

    return ctx.warnings


class _null_context:
    """Null context manager for when progress bar is disabled."""
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass
