# Phase 4: Integration - Research

**Researched:** 2026-02-05
**Domain:** Python CLI development, batch processing, HTML navigation links
**Confidence:** HIGH

## Summary

Phase 4 integrates the existing parser, renderer, and resolver into a production-ready CLI tool. The phase requires three main capabilities: (1) CLI interface with flexible input handling, (2) batch file processing with progress feedback, and (3) navigation link generation from OpenDisplayByName interactions.

The research confirms that **Click** is the optimal CLI library choice for this project. It provides mature, battle-tested functionality for argument parsing, progress bars, and colored output without the overhead of Typer's type-hint-based approach. The existing codebase uses plain Python dataclasses without Pydantic, making Click's explicit decorator style more consistent with the project architecture.

For navigation, the AHC `OpenDisplayByName` interaction structure has been verified in sample files. The target display name is extracted from `DL.DN("DISPLAY_NAME")` expressions, and these convert to relative HTML links using the flat output structure specified in CONTEXT.md.

**Primary recommendation:** Use Click 8.x for CLI with built-in progress bars and styled output. Keep the solution simple - no external dependencies beyond Click.

## Standard Stack

The established libraries/tools for this domain:

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| click | 8.3.x | CLI framework | Mature, explicit decorators, built-in progress/colors |
| pathlib | stdlib | Path handling | Modern Python path API, already used in codebase |
| glob | stdlib | File discovery | Recursive .ahc file matching |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| logging | stdlib | Log output | Verbose mode, error tracking |
| sys | stdlib | Exit codes | Return 0/1 based on success |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| click | typer | Typer adds Pydantic dep, type-hint style; Click is lighter, matches project style |
| click | argparse | argparse more verbose, no built-in progress/colors |
| click progressbar | rich | rich is more powerful but heavier; click.progressbar sufficient for file lists |

**Installation:**
```bash
pip install click>=8.0.0
```

## Architecture Patterns

### Recommended Project Structure
```
src/ahc_parser/
    cli/
        __init__.py          # Public exports
        main.py              # CLI entry point, @click.command
        batch.py             # Batch processing logic
        navigation.py        # OpenDisplayByName parsing
        output.py            # Output formatting, logging
```

### Pattern 1: Click Command with Multiple Input Types
**What:** Single command accepting file paths, globs, or directories
**When to use:** CLI needs flexible input (the "flexible input" requirement)
**Example:**
```python
# Source: Click documentation - Arguments with multiple values
import click
from pathlib import Path

@click.command()
@click.argument('inputs', nargs=-1, type=click.Path(exists=True))
@click.option('--output', '-o', type=click.Path(), required=False,
              help='Output directory for HTML files')
@click.option('--database', '-d', type=click.Path(exists=True),
              help='Path to AHC database for resolution')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
@click.option('--quiet', '-q', is_flag=True, help='Suppress non-error output')
def convert(inputs, output, database, verbose, quiet):
    """Convert AHC files to HTML5.

    INPUTS can be files, directories, or glob patterns.
    """
    pass
```

### Pattern 2: Batch Processing with Progress Bar
**What:** Process file list with visual progress feedback
**When to use:** Converting multiple files with per-file status
**Example:**
```python
# Source: Click documentation - Progress bars
import click

def process_batch(files, output_dir, db_path, verbose):
    """Process multiple files with progress tracking."""
    succeeded = []
    failed = []

    with click.progressbar(files, label='Converting') as bar:
        for file_path in bar:
            try:
                result = convert_single_file(file_path, output_dir, db_path)
                succeeded.append(file_path)
                if verbose:
                    click.echo(f"  OK: {file_path.name}")
            except Exception as e:
                failed.append((file_path, str(e)))
                if verbose:
                    click.secho(f"  FAIL: {file_path.name}: {e}", fg='red')

    return succeeded, failed
```

### Pattern 3: Navigation Link Extraction
**What:** Parse OpenDisplayByName interactions to extract target displays
**When to use:** Building inter-display links during rendering
**Example:**
```python
# Pattern for extracting display name from DL.DN("NAME") expression
import re
from typing import Optional, List, Tuple
from lxml import etree

# Regex to extract display name from DL.DN("DISPLAY_NAME") pattern
DL_DN_PATTERN = re.compile(r'DL\.DN\("([^"]+)"\)')

def extract_navigation_targets(elem: etree._Element) -> List[Tuple[str, str]]:
    """
    Extract navigation targets from element's Interactions.

    Returns list of (element_name, target_display) tuples.
    """
    targets = []
    interactions = elem.find("Interactions")
    if interactions is None:
        return targets

    for interaction in interactions.findall("Interaction"):
        if interaction.get("Definition") != "OpenDisplayByName":
            continue

        # Find the DisplayRef argument
        expr_elem = interaction.find(".//MethodArgument[@Name='Display']/ExpressionValue")
        if expr_elem is not None and expr_elem.text:
            match = DL_DN_PATTERN.search(expr_elem.text)
            if match:
                target = match.group(1)
                targets.append((elem.get("Name", ""), target))

    return targets
```

### Pattern 4: Shared Database Session for Batch
**What:** Single database connection shared across batch processing
**When to use:** Processing multiple files that need gem/style resolution
**Example:**
```python
# Pre-resolve shared dependencies before batch
from ahc_parser.resolver import DatabaseSession, SessionCache

def batch_with_shared_session(files, output_dir, db_path):
    """Batch process with single database session."""
    with DatabaseSession(db_path) as db:
        cache = SessionCache()

        # Process all files with shared session
        for file_path in files:
            render_with_resolution(file_path, output_dir, db, cache)
```

### Anti-Patterns to Avoid
- **Opening database per file:** Creates N connections instead of 1; use shared session
- **Mixing progress bar with verbose logging:** Progress bar conflicts with interleaved output; use update() or disable bar in verbose mode
- **Hardcoding output paths:** Always use pathlib for cross-platform compatibility
- **Ignoring exit codes:** CLI tools should return 1 on any failure

## Don't Hand-Roll

Problems that look simple but have existing solutions:

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Argument parsing | Custom sys.argv parsing | click.command/option | Edge cases: quotes, escapes, Windows paths |
| Progress display | Custom progress counter | click.progressbar | Terminal width, rate limiting, ETA calculation |
| Colored output | ANSI escape codes | click.secho/style | Cross-platform, auto-strip when not TTY |
| Recursive file finding | Custom os.walk | pathlib.glob("**/*.ahc") | Handles symlinks, hidden files correctly |
| Path normalization | String manipulation | pathlib.Path | Cross-platform separators, resolve, relative_to |

**Key insight:** CLI tooling has decades of edge cases (Windows paths, Unicode filenames, terminal capabilities). Click handles these; custom code won't.

## Common Pitfalls

### Pitfall 1: Progress Bar vs Verbose Output Conflict
**What goes wrong:** Progress bar and verbose file-by-file logging interleave, creating garbled output
**Why it happens:** Click's progressbar updates in-place; echo() prints new lines
**How to avoid:** Either disable progress bar in verbose mode, or buffer verbose output until bar completes
**Warning signs:** Garbled terminal output, progress bar jumping around

### Pitfall 2: Windows Path Handling
**What goes wrong:** Paths with backslashes or spaces break on Windows
**Why it happens:** String-based path manipulation doesn't handle Windows conventions
**How to avoid:** Always use pathlib.Path, never string concatenation for paths
**Warning signs:** FileNotFoundError on Windows with valid-looking paths

### Pitfall 3: Missing Navigation Target Handling
**What goes wrong:** Links to non-existent displays cause broken hrefs
**Why it happens:** Source display references target that wasn't included in batch
**How to avoid:**
1. Collect all target display names during parsing
2. Compare against actually-generated files
3. Render missing targets as disabled links
**Warning signs:** 404s when clicking navigation links

### Pitfall 4: Database Connection Scope
**What goes wrong:** Connection closed mid-batch, queries fail
**Why it happens:** Using `with DatabaseSession()` inside the loop instead of around it
**How to avoid:** Open session before batch loop, close after all files processed
**Warning signs:** sqlite3.ProgrammingError about closed database

### Pitfall 5: Exit Code Semantics
**What goes wrong:** CLI returns 0 even when files failed, breaking automation
**Why it happens:** Forgetting to track failures and set exit code
**How to avoid:** Track succeeded/failed lists, call sys.exit(1) if any failures
**Warning signs:** CI/scripts continue after partial failures

## Code Examples

Verified patterns from official sources:

### Click Command with Options
```python
# Source: https://click.palletsprojects.com/en/stable/
import click

@click.command()
@click.argument('inputs', nargs=-1, type=click.Path(exists=True))
@click.option('--output', '-o', type=click.Path(),
              help='Output directory (required for multiple files)')
@click.option('--database', '-d', type=click.Path(exists=True),
              help='AHC database path for gem/style resolution')
@click.option('--verbose', '-v', is_flag=True,
              help='Show per-file processing details')
@click.option('--quiet', '-q', is_flag=True,
              help='Suppress all non-error output')
def ahc2html(inputs, output, database, verbose, quiet):
    """Convert AHC files to HTML5.

    Examples:

      ahc2html display.ahc

      ahc2html *.ahc -o output/

      ahc2html samples/ -o output/ -d ahc_samples.db
    """
    pass
```

### Progress Bar with Label
```python
# Source: https://click.palletsprojects.com/en/stable/utils/#showing-progress-bars
import click

files = list(Path(directory).glob("**/*.ahc"))
with click.progressbar(files, label='Converting files') as bar:
    for f in bar:
        process(f)
```

### Styled Output
```python
# Source: https://click.palletsprojects.com/en/stable/utils/#ansi-colors
import click

# Success message
click.secho('Conversion complete!', fg='green', bold=True)

# Error message
click.secho(f'Error: {message}', fg='red', err=True)

# Warning (to stderr)
click.secho(f'Warning: {message}', fg='yellow', err=True)
```

### Entry Point Configuration
```python
# In pyproject.toml:
[project.scripts]
ahc2html = "ahc_parser.cli.main:ahc2html"

# Or in setup.py/setup.cfg:
entry_points={
    'console_scripts': [
        'ahc2html=ahc_parser.cli.main:ahc2html',
    ],
}
```

### HTML Link for Navigation
```html
<!-- Working navigation link -->
<a href="TARGET_DISPLAY.html" class="nav-link">
  <!-- element content -->
</a>

<!-- Disabled link for missing target -->
<a href="#" class="nav-link nav-disabled"
   style="cursor: not-allowed; opacity: 0.5;"
   title="Target display not available: MISSING_DISPLAY">
  <!-- element content -->
</a>
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| argparse | click/typer | ~2014+ | Better UX, less boilerplate |
| os.path | pathlib | Python 3.4+ (2014) | Object-oriented, cross-platform |
| print() for CLI | click.echo/secho | click 2.0+ | TTY detection, encoding handling |

**Deprecated/outdated:**
- optparse: Replaced by argparse, then click
- string path manipulation: Use pathlib exclusively
- manual ANSI codes: Use click.style() or rich

## Open Questions

Things that couldn't be fully resolved:

1. **Interaction attachment to elements**
   - What we know: Interactions are children of Group/Gem elements, contain OpenDisplayByName with target
   - What's unclear: How to propagate navigation target to rendered SVG wrapper
   - Recommendation: During parsing, store interactions on BaseElement. During rendering, wrap clickable elements in `<a>` tags.

2. **Display name to filename mapping**
   - What we know: DL.DN("OPTIMIZER01_TARGET") references display by name
   - What's unclear: Whether display name matches filename exactly (OPTIMIZER01_TARGET.di.ahc?)
   - Recommendation: Assume {name}.html pattern; document in manifest if target not found

## Sources

### Primary (HIGH confidence)
- Click documentation (https://click.palletsprojects.com/en/stable/) - CLI patterns, progress bars, styling
- Python pathlib documentation - Path handling patterns
- Project codebase analysis - Existing renderer, resolver, manifest patterns

### Secondary (MEDIUM confidence)
- Typer documentation (https://typer.tiangolo.com/) - Alternative CLI approach evaluated
- Rich documentation (https://rich.readthedocs.io/) - Advanced progress bar options

### Tertiary (LOW confidence)
- WebSearch results on CLI comparison - General ecosystem landscape

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - Click is well-documented, mature, minimal dependencies
- Architecture: HIGH - Patterns derived from existing codebase and Click docs
- Pitfalls: HIGH - Based on documented issues and project-specific analysis
- Navigation: MEDIUM - XML structure verified in samples, but edge cases possible

**Research date:** 2026-02-05
**Valid until:** 60 days (Click is stable, unlikely to change significantly)
