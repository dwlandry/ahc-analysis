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
from ..resolver import (
    DatabaseSession,
    SessionCache,
    StyleResolver,
    GemResolver,
    ResolutionContext,
)

from jinja2 import Template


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
) -> BatchResult:
    """
    Process multiple AHC files with progress tracking.

    Uses a single database session for all files when database is provided,
    improving performance through connection reuse and shared cache.

    Args:
        files: List of AHC file paths to convert
        output_dir: Directory for output HTML files
        database: Path to AHC database for resolution (optional)
        verbose: Show per-file details
        quiet: Suppress non-error output

    Returns:
        BatchResult with succeeded/failed lists
    """
    succeeded: List[Path] = []
    failed: List[Tuple[Path, str]] = []
    total_warnings = 0

    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    # Collect all display names for navigation target validation
    available_displays = {f.stem for f in files}

    if database:
        # Batch with shared database session
        result = _process_with_database(
            files, output_dir, database, available_displays,
            verbose, quiet, succeeded, failed
        )
        total_warnings = result
    else:
        # Batch without database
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
                    output_path = output_dir / f"{file_path.stem}.html"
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
                output_path = output_dir / f"{file_path.stem}.html"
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
