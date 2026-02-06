"""CLI entry point for AHC to HTML5 conversion.

Provides the ahc2html command with flexible input handling,
output directory configuration, and database resolution support.
"""

import sys
from pathlib import Path
from typing import Optional, Tuple

import click

from ..parser import parse_ahc_file
from ..renderer.html import render_display_to_html, render_display_with_resolution
from .batch import process_batch


@click.command()
@click.argument('inputs', nargs=-1, type=click.Path(exists=True))
@click.option(
    '--output', '-o',
    type=click.Path(),
    help='Output directory for HTML files (required for multiple inputs)'
)
@click.option(
    '--database', '-d',
    type=click.Path(exists=True),
    help='Path to AHC database for gem/style resolution'
)
@click.option(
    '--verbose', '-v',
    is_flag=True,
    help='Show detailed processing information'
)
@click.option(
    '--quiet', '-q',
    is_flag=True,
    help='Suppress all non-error output'
)
def ahc2html(
    inputs: Tuple[str, ...],
    output: Optional[str],
    database: Optional[str],
    verbose: bool,
    quiet: bool,
) -> None:
    """Convert AHC files to HTML5.

    INPUTS can be one or more AHC files or directories containing AHC files.

    Examples:

        ahc2html display.ahc

        ahc2html *.ahc -o output/

        ahc2html samples/ -o output/ -d ahc_samples.db
    """
    if not inputs:
        click.echo("Error: No input files specified.", err=True)
        click.echo("Run 'ahc2html --help' for usage information.", err=True)
        sys.exit(1)

    # Validate options
    if verbose and quiet:
        click.echo("Error: --verbose and --quiet cannot be used together.", err=True)
        sys.exit(1)

    # Collect all AHC files from inputs
    files = _collect_ahc_files(inputs)

    if not files:
        click.echo("Error: No AHC files found in specified inputs.", err=True)
        sys.exit(1)

    # Detect directory inputs for directory-based resolution
    source_dirs = [Path(p) for p in inputs if Path(p).is_dir()]

    # Determine output handling
    if len(files) > 1 and not output:
        click.echo("Error: --output directory required for multiple files.", err=True)
        sys.exit(1)

    # Determine output path handling
    if len(files) == 1 and not output:
        # Single file without --output: output alongside source
        output_path = files[0].with_suffix('.html')
        output_dir = None
    elif output:
        # Output directory specified
        output_dir = Path(output)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = None  # Will be computed per-file
    else:
        output_dir = None
        output_path = None

    # Process files
    if len(files) > 1:
        # Batch processing with progress bar
        result = process_batch(
            files,
            output_dir,
            database,
            verbose,
            quiet,
            source_dirs=source_dirs if not database else None,
        )
        succeeded = len(result.succeeded)
        failed = len(result.failed)
    else:
        # Single file processing
        succeeded = 0
        failed = 0
        # Compute output path for single file with --output
        if output_path is None and output_dir is not None:
            output_path = output_dir / f"{files[0].stem}.html"
        try:
            _convert_single_file(files[0], output_path, database, verbose, quiet)
            succeeded = 1
            if verbose:
                click.secho(f"  OK: {files[0].name}", fg='green')
        except Exception as e:
            failed = 1
            if not quiet:
                click.secho(f"  FAIL: {files[0].name}: {e}", fg='red', err=True)

    # Summary
    if not quiet:
        if failed == 0:
            click.secho(f"Converted {succeeded} file(s) successfully.", fg='green')
        else:
            click.secho(
                f"Completed: {succeeded} succeeded, {failed} failed.",
                fg='yellow' if succeeded > 0 else 'red'
            )

    # Exit code
    sys.exit(1 if failed > 0 else 0)


def _collect_ahc_files(inputs: Tuple[str, ...]) -> list[Path]:
    """Collect renderable AHC files from input paths.

    Only collects file types that contain visual elements:
    .di.ahc (Display), .cd.ahc (ContextualDisplay),
    .gc.ahc (GemClass), .lot.ahc (LayoutTemplate).
    Excludes .sv.ahc (StandardValue) which are style definitions.
    """
    # File type suffixes that can be rendered (have contained_elements)
    renderable_suffixes = {'.di.ahc', '.cd.ahc', '.gc.ahc', '.lot.ahc'}

    def _is_renderable(p: Path) -> bool:
        name_lower = p.name.lower()
        return any(name_lower.endswith(s) for s in renderable_suffixes)

    files = []
    for input_path in inputs:
        path = Path(input_path)
        if path.is_file():
            if path.suffix.lower() == '.ahc':
                files.append(path)
        elif path.is_dir():
            files.extend(f for f in path.glob('**/*.ahc') if _is_renderable(f))
    return sorted(files)


def _convert_single_file(
    input_path: Path,
    output_path: Path,
    database: Optional[str],
    verbose: bool,
    quiet: bool,
) -> None:
    """Convert a single AHC file to HTML."""
    # Parse AHC file
    result = parse_ahc_file(str(input_path))

    if result.document is None:
        raise ValueError(f"Failed to parse: {', '.join(str(w) for w in result.warnings)}")

    # Render to HTML
    if database:
        manifest = render_display_with_resolution(
            result.document,
            output_path,
            database,
        )
        if verbose and manifest.warnings:
            for warning in manifest.warnings[:5]:  # Limit verbose output
                click.echo(f"    Warning: {warning}")
    else:
        warnings = render_display_to_html(result.document, output_path)
        if verbose and warnings:
            for warning in warnings[:5]:
                click.echo(f"    Warning: {warning}")


if __name__ == '__main__':
    ahc2html()
