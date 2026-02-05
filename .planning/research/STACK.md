# Technology Stack

**Project:** AHC-to-HTML5 Industrial Graphics Converter
**Researched:** 2026-02-04
**Overall Confidence:** HIGH

## Executive Summary

This stack is optimized for a Python-based XML-to-SVG/HTML5 converter processing industrial graphics from DeltaV Live AHC files. The recommendations prioritize:

1. **Stability over novelty** - Production-ready libraries with proven track records
2. **Performance at scale** - 4847 AHC files require efficient batch processing
3. **Type safety** - Complex graphic primitives benefit from strong typing
4. **Maintainability** - Clear code over clever code

---

## Recommended Stack

### Python Runtime

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| Python | 3.12.x or 3.13.x | Runtime | 3.12 is mature with full library support; 3.13 is current stable. Avoid 3.14 until libraries catch up (zstd stdlib is nice but zstandard works fine). | HIGH |

**Rationale:** Python 3.12 has the best ecosystem compatibility. Python 3.13 is acceptable. Python 3.14 brings stdlib zstd but some libraries may lag on support.

---

### Core Processing Libraries

| Library | Version | Purpose | Why | Confidence |
|---------|---------|---------|-----|------------|
| **lxml** | 6.0.2 | XML parsing | 10-25x faster than stdlib ElementTree for large files. Full XPath 1.0 support. `getparent()`, `getnext()`, `getprevious()` for tree navigation. Schema validation available. | HIGH |
| **defusedxml** | 0.7.1 | Security wrapper | Protects against billion laughs, XXE attacks. Use for any untrusted input paths. Wraps lxml/ElementTree transparently. | HIGH |

**Why lxml over ElementTree:**
- AHC files are XML with complex nested structures (Groups containing Gems containing shapes)
- Need parent/sibling navigation for resolving component references
- XPath support simplifies querying specific element types
- Performance matters when processing 4847 files

**When to use defusedxml:** If AHC files come from untrusted sources. For internal DeltaV exports, standard lxml is fine.

**Source:** [lxml.de](https://lxml.de/), [PyPI lxml 6.0.2](https://pypi.org/project/lxml/)

---

### SVG Generation

| Library | Version | Purpose | Why | Confidence |
|---------|---------|---------|-----|------------|
| **drawsvg** | 2.4.1 | SVG generation | Actively maintained (Jan 2026). Clean API for shapes, paths, text. Supports gradients, patterns, groups. PNG export via Cairo. | HIGH |

**Why drawsvg over alternatives:**

| Library | Status | Recommendation |
|---------|--------|----------------|
| **drawsvg** | Active (2.4.1, Jan 2026) | **USE THIS** - Modern API, well-maintained |
| svgwrite | UNMAINTAINED (1.4.3, Jul 2022) | AVOID - No new features, bugfixes only |
| pycairo | Active but lower-level | Use as drawsvg backend for PNG, not primary |
| lxml direct | Possible but manual | Too verbose for complex graphics |

**drawsvg key capabilities:**
```python
import drawsvg as draw

d = draw.Drawing(800, 600, origin='center')
d.append(draw.Rectangle(-100, -50, 200, 100, fill='blue'))
d.append(draw.Line(0, 0, 100, 100, stroke='black', stroke_width=2))
d.append(draw.Text('Label', 14, 0, 0, text_anchor='middle'))
d.save_svg('output.svg')
```

**Source:** [drawsvg GitHub](https://github.com/cduck/drawSvg), [PyPI drawsvg 2.4.1](https://pypi.org/project/drawsvg/)

---

### HTML Templating

| Library | Version | Purpose | Why | Confidence |
|---------|---------|---------|-----|------------|
| **Jinja2** | 3.1.6 | HTML generation | Industry standard (26% market share). Template inheritance, macros, filters. Flask/Django compatible. | HIGH |

**Why Jinja2:**
- De facto standard for Python HTML templating
- Template inheritance allows base layout + per-graphic content
- Separation of HTML structure from Python logic
- Excellent documentation and tooling support

**Usage pattern:**
```python
from jinja2 import Environment, FileSystemLoader

env = Environment(loader=FileSystemLoader('templates'))
template = env.get_template('graphic.html')
html = template.render(svg_content=svg_string, title=graphic_name)
```

**Source:** [Jinja2 docs](https://jinja.palletsprojects.com/), [PyPI Jinja2 3.1.6](https://pypi.org/project/Jinja2/)

---

### Database Access

| Library | Version | Purpose | Why | Confidence |
|---------|---------|---------|-----|------------|
| **sqlite3** | stdlib | SQLite access | Built-in, zero dependencies. Sufficient for read-only queries. | HIGH |

**Best practices for 4847-file processing:**
```python
import sqlite3

conn = sqlite3.connect('ahc_database.db')
conn.row_factory = sqlite3.Row  # Dict-like access
conn.execute("PRAGMA journal_mode = WAL")  # Better concurrent reads
conn.execute("PRAGMA mmap_size = 268435456")  # 256MB memory-mapped I/O
```

**Performance tips:**
- Use `executemany()` for batch operations
- Create indexes on frequently queried columns (graphic name, component references)
- Use context manager for automatic connection cleanup
- WAL mode allows concurrent reads during processing

**Source:** [Python sqlite3 docs](https://docs.python.org/3/library/sqlite3.html)

---

### Compression

| Library | Version | Purpose | Why | Confidence |
|---------|---------|---------|-----|------------|
| **zstandard** | 0.25.0 | zstd decompression | Mature, feature-rich bindings. Streaming support. Dictionary support. Works on Python 3.8+. | HIGH |

**Why zstandard over alternatives:**

| Library | Recommendation |
|---------|----------------|
| **zstandard** (indygreg) | **USE THIS** - Full-featured, streaming, dictionaries |
| compression.zstd (stdlib) | Python 3.14+ only, fewer features |
| zstd (simple) | Too basic, no streaming/dictionaries |
| pyzstd | Good alternative, but zstandard has more adoption |

**Usage:**
```python
import zstandard as zstd

dctx = zstd.ZstdDecompressor()
xml_bytes = dctx.decompress(compressed_blob)
xml_string = xml_bytes.decode('utf-8')
```

**Source:** [python-zstandard docs](https://python-zstandard.readthedocs.io/), [PyPI zstandard 0.25.0](https://pypi.org/project/zstandard/)

---

### Data Modeling

| Library | Version | Purpose | Why | Confidence |
|---------|---------|---------|-----|------------|
| **dataclasses** | stdlib | Internal data structures | Zero dependencies. Fast. Good for shapes, groups, graphics. | HIGH |
| **Pydantic** | 2.12.5 | Config validation (optional) | Runtime validation if needed for config files or external input. | MEDIUM |

**When to use each:**
- **dataclasses**: Internal shape representations (Rectangle, Line, Text, etc.)
- **Pydantic**: Configuration files, user input validation, API boundaries

**Example data model:**
```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class Rectangle:
    x: float
    y: float
    width: float
    height: float
    fill: Optional[str] = None
    stroke: Optional[str] = None
    stroke_width: float = 1.0
```

**Source:** [dataclasses docs](https://docs.python.org/3/library/dataclasses.html), [Pydantic docs](https://docs.pydantic.dev/)

---

### CLI Interface

| Library | Version | Purpose | Why | Confidence |
|---------|---------|---------|-----|------------|
| **Typer** | 0.21.1 | CLI framework | Built on Click. Type hints drive argument parsing. Less boilerplate. | HIGH |
| **Rich** | 14.3.2 | Terminal output | Progress bars, tables, colors. Integrates with Typer. | HIGH |

**Why Typer over alternatives:**

| Library | Recommendation |
|---------|----------------|
| **Typer** | **USE THIS** - Modern, type-hint driven, built on Click |
| Click | Good but more verbose than Typer |
| argparse | Too manual, no progress/colors built-in |

**CLI example:**
```python
import typer
from rich.progress import track

app = typer.Typer()

@app.command()
def convert(
    input_db: Path,
    output_dir: Path,
    graphic_name: str = typer.Option(None, help="Convert single graphic")
):
    """Convert AHC graphics to HTML5."""
    for file in track(files, description="Converting..."):
        process(file)
```

**Source:** [Typer docs](https://typer.tiangolo.com/), [Rich docs](https://rich.readthedocs.io/)

---

### File System

| Library | Version | Purpose | Why | Confidence |
|---------|---------|---------|-----|------------|
| **pathlib** | stdlib | Path manipulation | Object-oriented, cross-platform. Modern Python standard. | HIGH |

**Best practices:**
```python
from pathlib import Path

output_dir = Path("output")
output_dir.mkdir(parents=True, exist_ok=True)

svg_path = output_dir / f"{graphic_name}.svg"
svg_path.write_text(svg_content)
```

**Source:** [pathlib docs](https://docs.python.org/3/library/pathlib.html)

---

### Unit Conversion (EMU to Pixels)

| Technology | Implementation | Purpose | Why | Confidence |
|------------|----------------|---------|-----|------------|
| **Custom module** | Pure Python | EMU conversion | Simple math, no library needed | HIGH |

**EMU (English Metric Units) reference:**
- 914,400 EMUs = 1 inch
- 96 DPI standard screen = 9,525 EMUs per pixel
- Formula: `pixels = emu / 9525`

**Implementation:**
```python
# constants.py
EMU_PER_INCH = 914400
DEFAULT_DPI = 96
EMU_PER_PIXEL = EMU_PER_INCH / DEFAULT_DPI  # 9525

def emu_to_pixels(emu: int, dpi: int = DEFAULT_DPI) -> float:
    """Convert EMU to pixels at specified DPI."""
    return emu * dpi / EMU_PER_INCH

def emu_to_inches(emu: int) -> float:
    """Convert EMU to inches."""
    return emu / EMU_PER_INCH
```

**Source:** [OOXML EMU documentation](https://startbigthinksmall.wordpress.com/2010/01/04/points-inches-and-emus-measuring-units-in-office-open-xml/)

---

## Alternatives Considered

| Category | Recommended | Alternative | Why Not |
|----------|-------------|-------------|---------|
| XML Parsing | lxml | ElementTree | Slower, no parent navigation, limited XPath |
| XML Parsing | lxml | BeautifulSoup | Designed for HTML, overkill for clean XML |
| SVG Generation | drawsvg | svgwrite | Unmaintained since 2022 |
| SVG Generation | drawsvg | raw lxml | Too verbose for complex graphics |
| Templating | Jinja2 | Mako | Less ecosystem support, similar performance |
| Templating | Jinja2 | Django templates | Requires Django, unnecessary for this project |
| CLI | Typer | Click | More boilerplate |
| CLI | Typer | argparse | Manual, no modern features |
| Compression | zstandard | stdlib zstd | Python 3.14+ only |
| Compression | zstandard | zstd (simple) | No streaming, limited features |

---

## What NOT to Use

| Technology | Why Avoid |
|------------|-----------|
| **svgwrite** | Unmaintained since July 2022. Use drawsvg instead. |
| **xml.dom.minidom** | Slow, memory-hungry, outdated API |
| **xml.sax** | Too low-level for this use case |
| **BeautifulSoup** | Designed for messy HTML, not clean XML |
| **Pillow/PIL** | Raster graphics, not vector. Use only if PNG thumbnails needed. |
| **matplotlib** | Charting library, wrong tool for industrial graphics |
| **reportlab** | PDF-focused, SVG support is secondary |
| **asyncio** | Overkill for batch file processing, adds complexity |

---

## Installation

```bash
# Core dependencies
pip install lxml==6.0.2 drawsvg==2.4.1 Jinja2==3.1.6 zstandard==0.25.0

# CLI and output formatting
pip install typer==0.21.1 rich==14.3.2

# Optional: validation for config files
pip install pydantic==2.12.5

# Optional: PNG output from SVG (requires Cairo system library)
pip install cairosvg
```

**requirements.txt:**
```
lxml>=6.0.0,<7.0.0
drawsvg>=2.4.0,<3.0.0
Jinja2>=3.1.0,<4.0.0
zstandard>=0.25.0,<1.0.0
typer>=0.21.0,<1.0.0
rich>=14.0.0,<15.0.0
```

**Optional requirements-dev.txt:**
```
pytest>=8.0.0
pytest-cov>=4.0.0
mypy>=1.0.0
ruff>=0.1.0
```

---

## Development Environment

```bash
# Create virtual environment
python -m venv .venv

# Activate (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Activate (Git Bash / Linux / Mac)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

---

## Type Checking Setup

**pyproject.toml:**
```toml
[tool.mypy]
python_version = "3.12"
strict = true
warn_return_any = true
warn_unused_configs = true

[[tool.mypy.overrides]]
module = ["lxml.*", "drawsvg.*"]
ignore_missing_imports = true
```

---

## Sources

### Verified (HIGH Confidence)
- [lxml 6.0.2 - PyPI](https://pypi.org/project/lxml/) - Version verified Feb 2026
- [drawsvg 2.4.1 - PyPI](https://pypi.org/project/drawsvg/) - Version verified Feb 2026
- [Jinja2 3.1.6 - PyPI](https://pypi.org/project/Jinja2/) - Version verified Feb 2026
- [zstandard 0.25.0 - PyPI](https://pypi.org/project/zstandard/) - Version verified Feb 2026
- [Typer 0.21.1 - PyPI](https://pypi.org/project/typer/) - Version verified Feb 2026
- [Rich 14.3.2 - PyPI](https://pypi.org/project/rich/) - Version verified Feb 2026
- [Python versions - python.org](https://www.python.org/downloads/) - 3.14.3 current, 3.13/3.12 stable
- [lxml performance benchmarks](https://lxml.de/performance.html)
- [ElementTree API docs](https://docs.python.org/3/library/xml.etree.elementtree.html)
- [sqlite3 docs](https://docs.python.org/3/library/sqlite3.html)
- [pathlib docs](https://docs.python.org/3/library/pathlib.html)

### Cross-Referenced (MEDIUM Confidence)
- [EMU units in OOXML](https://startbigthinksmall.wordpress.com/2010/01/04/points-inches-and-emus-measuring-units-in-office-open-xml/)
- [SQLite performance tips](https://charlesleifer.com/blog/going-fast-with-sqlite-and-python/)
- [drawsvg GitHub](https://github.com/cduck/drawSvg)
- [svgwrite UNMAINTAINED notice](https://github.com/mozman/svgwrite)

---

## Stack Summary

| Layer | Technology | Version |
|-------|------------|---------|
| Runtime | Python | 3.12.x / 3.13.x |
| XML Parsing | lxml | 6.0.2 |
| SVG Generation | drawsvg | 2.4.1 |
| HTML Templating | Jinja2 | 3.1.6 |
| Compression | zstandard | 0.25.0 |
| Database | sqlite3 | stdlib |
| Data Models | dataclasses | stdlib |
| CLI | Typer + Rich | 0.21.1 / 14.3.2 |
| Paths | pathlib | stdlib |

**Total external dependencies:** 6 (lxml, drawsvg, Jinja2, zstandard, typer, rich)
