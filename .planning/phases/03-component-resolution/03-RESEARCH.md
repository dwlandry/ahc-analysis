# Phase 3: Component Resolution - Research

**Researched:** 2026-02-05
**Domain:** SQLite database access, zstd decompression, XML parsing, recursive component resolution
**Confidence:** HIGH

## Summary

This phase resolves Gem component references and GL.Library.* style references from the SQLite database. The database stores compressed AHC content using zstd-3 compression without content size in frame headers, requiring streaming decompression. Resolution involves: (1) querying database by filename pattern matching, (2) decompressing zstd content via stream_reader, (3) parsing XML to extract elements or style values, and (4) recursively resolving nested Gem references with depth and circular reference protection.

The existing codebase already has robust patterns for XML parsing (lxml with registry-based handlers), rendering (registry with context), and graceful degradation (warnings list, placeholder rendering). Phase 3 extends these patterns to include database-backed resolution with caching.

**Primary recommendation:** Use zstandard library with stream_reader for decompression, single database connection per render session with lazy Gem loading, simple dict cache for resolved content, and extend existing RenderContext to carry resolution state.

## Standard Stack

The established libraries/tools for this domain:

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| zstandard | 0.25.0 | Decompress zstd-3 content from database | Official Python bindings, well-maintained, handles streaming |
| sqlite3 | stdlib | Query compressed_files table | Built-in, no external dependency needed |
| lxml | 5.0.0+ | Parse decompressed GemClass/SharedValue XML | Already in project, handles huge_tree |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| io | stdlib | BytesIO for stream_reader input | Wrap database BLOB for decompression |
| contextlib | stdlib | closing() for connection cleanup | Ensure database connections close |
| json | stdlib | Write manifest JSON output | Dependency manifest generation |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| zstandard | python-zstd | zstandard is more actively maintained, better streaming support |
| dict cache | functools.lru_cache | LRU adds complexity without benefit for single-session caching |
| sqlite3 | sqlalchemy | Overkill for simple SELECT queries |

**Installation:**
```bash
pip install zstandard>=0.23.0
```

**Note:** zstandard 0.25.0 is already installed in the environment.

## Architecture Patterns

### Recommended Project Structure
```
src/ahc_parser/
├── resolver/            # NEW: Component resolution
│   ├── __init__.py
│   ├── database.py      # Database connection, query, decompress
│   ├── gem_resolver.py  # Gem definition resolution
│   ├── style_resolver.py # SharedValue style resolution
│   └── cache.py         # Session cache for resolved content
├── renderer/
│   ├── context.py       # EXTEND: Add resolver reference
│   └── containers.py    # EXTEND: Gem rendering with resolution
└── ...
```

### Pattern 1: Database Context Manager
**What:** Single connection per render session with automatic cleanup
**When to use:** All database access during rendering
**Example:**
```python
# Source: Python sqlite3 docs, contextlib.closing pattern
from contextlib import closing
import sqlite3

class DatabaseSession:
    """Database session for component resolution."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._conn: Optional[sqlite3.Connection] = None

    def __enter__(self) -> "DatabaseSession":
        self._conn = sqlite3.connect(self.db_path)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._conn:
            self._conn.close()
            self._conn = None
        return False  # Don't suppress exceptions

    def query_file(self, pattern: str) -> Optional[bytes]:
        """Query compressed content by filename pattern."""
        cursor = self._conn.execute(
            "SELECT data FROM compressed_files WHERE sha256_original LIKE ?",
            (pattern,)
        )
        row = cursor.fetchone()
        return row[0] if row else None
```

### Pattern 2: Streaming Decompression
**What:** Use stream_reader for zstd content without size in frame header
**When to use:** All database BLOB decompression
**Example:**
```python
# Source: python-zstandard docs - decompressor.html
import zstandard as zstd
import io

def decompress_content(compressed: bytes) -> str:
    """Decompress zstd content without known size."""
    decompressor = zstd.ZstdDecompressor()
    with decompressor.stream_reader(io.BytesIO(compressed)) as reader:
        decompressed = reader.read()
    return decompressed.decode('utf-8')
```

### Pattern 3: Resolution Stack for Circular Detection
**What:** Track Gem definitions being resolved to detect cycles
**When to use:** Recursive Gem resolution
**Example:**
```python
from dataclasses import dataclass, field
from typing import Set, List

@dataclass
class ResolutionContext:
    """Track resolution state for cycle and depth detection."""
    resolution_stack: List[str] = field(default_factory=list)
    max_depth: int = 10

    def can_resolve(self, definition: str) -> tuple[bool, str]:
        """Check if definition can be resolved."""
        if definition in self.resolution_stack:
            return False, f"Circular reference: {' -> '.join(self.resolution_stack)} -> {definition}"
        if len(self.resolution_stack) >= self.max_depth:
            return False, f"Depth limit exceeded at {definition}"
        return True, ""

    def push(self, definition: str) -> "ResolutionContext":
        """Create child context with definition added to stack."""
        return ResolutionContext(
            resolution_stack=self.resolution_stack + [definition],
            max_depth=self.max_depth
        )
```

### Pattern 4: Definition to Filename Mapping
**What:** Convert Gem definition path to database search pattern
**When to use:** Gem resolution lookup
**Example:**
```python
def definition_to_pattern(definition: str, file_type: str = "gc") -> str:
    """
    Convert definition path to database filename pattern.

    'Blending.Blend_DataEntry' -> '%Blend_DataEntry.gc.ahc'
    'Library.REACTOR_VESSEL4' -> '%REACTOR_VESSEL4.gc.ahc'
    'GL.Library.S_VesselColor' -> '%S_VesselColor.sv.ahc'
    """
    # Take the last component of the definition path
    name = definition.split('.')[-1]
    return f"%{name}.{file_type}.ahc"
```

### Anti-Patterns to Avoid
- **Query-per-element:** Don't query database for each element; cache resolved content
- **Synchronous decompress():** Don't use ZstdDecompressor.decompress() - fails on frames without content size
- **Global connection:** Don't use module-level database connection; use per-session context
- **String-based cycle detection:** Don't use string matching for cycles; use set membership

## Don't Hand-Roll

Problems that look simple but have existing solutions:

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Zstd decompression | Custom streaming loop | zstandard.stream_reader() | Handles edge cases, memory efficient |
| SQL injection prevention | String formatting | Parameterized queries (?) | Security, correctness |
| XML parsing | regex/string manipulation | lxml.etree (existing) | Handles encoding, entities, namespaces |
| Connection cleanup | try/finally | context manager | More robust, cleaner code |
| JSON serialization | Manual string building | json.dumps(indent=2) | Handles escaping, formatting |

**Key insight:** The codebase already has proven patterns for XML parsing and element handling. Extend those patterns rather than creating new approaches.

## Common Pitfalls

### Pitfall 1: Decompression Without Stream Reader
**What goes wrong:** `ZstdError: could not determine content size in frame header`
**Why it happens:** The database stores zstd content without content size metadata
**How to avoid:** Always use `stream_reader(io.BytesIO(data))` not `decompress(data)`
**Warning signs:** ZstdError exception on any database content

### Pitfall 2: Missing Context Manager for Database
**What goes wrong:** ResourceWarning, connection leaks, locked database files
**Why it happens:** sqlite3 connections don't auto-close with context manager (it only handles transactions)
**How to avoid:** Use `contextlib.closing()` or explicit `__enter__`/`__exit__` with close()
**Warning signs:** "database is locked" errors, ResourceWarning in logs

### Pitfall 3: Infinite Recursion on Circular Gems
**What goes wrong:** RecursionError, stack overflow
**Why it happens:** Gem A contains Gem B which contains Gem A
**How to avoid:** Track resolution stack, check before recursing
**Warning signs:** Very slow rendering, eventual crash

### Pitfall 4: Case Sensitivity in Filename Matching
**What goes wrong:** Gem not found even though it exists
**Why it happens:** Windows paths may have inconsistent casing
**How to avoid:** Use LIKE with wildcard prefix, consider COLLATE NOCASE if needed
**Warning signs:** "Gem not found" warnings for gems that exist in database

### Pitfall 5: Forgetting Gem.* References in Text Labels
**What goes wrong:** Text elements show "Gem.EqTitle" instead of resolved value
**Why it happens:** GemClass elements have `<Label><Reference>Gem.EqTitle</Reference></Label>`
**How to avoid:** Resolve Gem.* references from custom_properties during rendering
**Warning signs:** Raw reference strings appearing in rendered output

## Code Examples

Verified patterns from official sources:

### Database Query and Decompress
```python
# Source: sqlite3 docs + zstandard docs combined
import sqlite3
import zstandard as zstd
import io
from contextlib import closing

def load_gem_content(db_path: str, definition: str) -> Optional[str]:
    """Load and decompress a GemClass by definition."""
    pattern = f"%{definition.split('.')[-1]}.gc.ahc"

    with closing(sqlite3.connect(db_path)) as conn:
        cursor = conn.execute(
            "SELECT data FROM compressed_files WHERE sha256_original LIKE ?",
            (pattern,)
        )
        row = cursor.fetchone()
        if not row:
            return None

        # Decompress with streaming (required for zstd-3 without content size)
        decompressor = zstd.ZstdDecompressor()
        with decompressor.stream_reader(io.BytesIO(row[0])) as reader:
            return reader.read().decode('utf-8')
```

### SharedValue Color Extraction
```python
# Source: Verified against actual S_VesselColor.sv.ahc content
from lxml import etree
from typing import Optional
from ..converters.colors import ColorValue, parse_color

def extract_color_from_shared_value(xml_content: str) -> Optional[ColorValue]:
    """
    Extract color from SharedValue XML.

    Structure: <StandardValue><Value><Value><SolidColorBrush><Color>#FFRRGGBB</Color>
    """
    root = etree.fromstring(xml_content.encode('utf-8'))

    # Try default value first (under <Value><Value>)
    color_elem = root.find('.//Value/Value/SolidColorBrush/Color')
    if color_elem is not None and color_elem.text:
        return parse_color(color_elem.text)

    # Fallback to first theme value
    color_elem = root.find('.//ThemeValues/ThemeValue/Value/SolidColorBrush/Color')
    if color_elem is not None and color_elem.text:
        return parse_color(color_elem.text)

    return None
```

### SharedValue Numeric Extraction
```python
# Source: Verified against actual S_LightLine.sv.ahc content
def extract_measurement_from_shared_value(xml_content: str) -> Optional[int]:
    """
    Extract numeric measurement from SharedValue XML.

    Structure: <StandardValue><Value><Value>6350</Value>
    """
    root = etree.fromstring(xml_content.encode('utf-8'))

    # Default value under <Value><Value>
    value_elem = root.find('.//Value/Value')
    if value_elem is not None and value_elem.text:
        try:
            return int(value_elem.text)
        except ValueError:
            pass

    return None
```

### Manifest Generation
```python
# Source: json stdlib
import json
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any

@dataclass
class DependencyManifest:
    """Manifest of resolved and unresolved dependencies."""
    display: str
    resolved: Dict[str, List[str]] = field(default_factory=lambda: {"gems": [], "styles": []})
    unresolved: Dict[str, List[Dict[str, str]]] = field(default_factory=lambda: {"gems": [], "styles": []})
    warnings: List[str] = field(default_factory=list)

    def add_resolved_gem(self, name: str):
        self.resolved["gems"].append(name)

    def add_unresolved_gem(self, name: str, reason: str):
        self.unresolved["gems"].append({"name": name, "reason": reason})

    def to_json(self, pretty: bool = True) -> str:
        indent = 2 if pretty else None
        return json.dumps(asdict(self), indent=indent)

    def write(self, path: str):
        with open(path, 'w', encoding='utf-8') as f:
            f.write(self.to_json())
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| zstd.decompress() | zstd.stream_reader() | zstandard 0.10+ | Required for frames without content size |
| sqlite3 with context manager (transaction only) | Explicit close() or closing() | Python 3.13 | ResourceWarning if not closed |

**Deprecated/outdated:**
- `zstd` package (python-zstd): Use `zstandard` instead - better maintained, better streaming support

## Open Questions

Things that couldn't be fully resolved:

1. **Theme Selection for SharedValues**
   - What we know: SharedValues have multiple theme variants (DB, TAN, DG, MOT, LB, MGR)
   - What's unclear: Which theme should be default without explicit configuration
   - Recommendation: Use `<Value><Value>` (non-themed default) which exists in all tested files

2. **Gem Variable Resolution (Gem.EqTitle)**
   - What we know: GemClass elements reference Gem.* variables that come from custom_properties
   - What's unclear: Exact precedence when both default and override exist
   - Recommendation: Override (from Gem instance) takes precedence over default (from GemClass definition)

## Sources

### Primary (HIGH confidence)
- [python-zstandard docs](https://python-zstandard.readthedocs.io/en/latest/decompressor.html) - stream_reader API, error handling
- [Python sqlite3 docs](https://docs.python.org/3/library/sqlite3.html) - connection patterns, context manager behavior
- Local database analysis - verified schema and content formats

### Secondary (MEDIUM confidence)
- [Robin's Blog - sqlite3 gotcha](https://blog.rtwilson.com/a-python-sqlite3-context-manager-gotcha/) - context manager doesn't close connection

### Tertiary (LOW confidence)
- None

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - verified against installed packages and official docs
- Architecture: HIGH - extends existing proven codebase patterns
- Pitfalls: HIGH - verified through actual database testing

**Research date:** 2026-02-05
**Valid until:** 2026-03-05 (stable libraries, 30 days)
