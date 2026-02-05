# Phase 6: Directory-Based Resolution - Research

**Researched:** 2026-02-05
**Domain:** Directory-based AHC file resolution for loose exports
**Confidence:** HIGH

## Summary

This phase implements directory-based resolution for Gem definitions and StandardValue styles from loose .ahc files in the Jefferson export directory. The current codebase already has database-backed resolution (GemResolver, StyleResolver) using SQLite. This phase creates parallel resolvers that scan filesystem directories instead.

The approach is straightforward:
1. Build a filename index mapping definition names to file paths
2. Parse XML files on demand (lazy loading)
3. Reuse existing parsing and caching infrastructure
4. Add Display BackgroundColor support for theming

**Primary recommendation:** Create DirectoryResolver class that wraps both gem and style resolution with a shared filename index built on first access.

## Standard Stack

This phase uses existing project stack - no new libraries required.

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pathlib | stdlib | File path operations | Already used throughout codebase |
| lxml | 5.x | XML parsing | Already used for all AHC parsing |
| dataclasses | stdlib | Data structures | Consistent with existing models |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| typing | stdlib | Type hints | All new code |
| logging | stdlib | Debug output | Resolution tracking |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| pathlib.glob() | os.walk() | pathlib integrates better with existing code |
| New cache class | SessionCache | Reuse existing cache, avoid duplication |

**Installation:**
No additional dependencies required.

## Architecture Patterns

### Recommended Project Structure
```
src/ahc_parser/resolver/
    __init__.py           # Add DirectoryResolver exports
    directory_resolver.py # NEW: Main directory-based resolver
    gem_resolver.py       # Extend for directory source (optional)
    style_resolver.py     # Extend for directory source (optional)
    cache.py              # No changes needed

src/ahc_parser/models/
    documents.py          # Add background_color to Display

src/ahc_parser/parser/
    xml_parser.py         # Parse BackgroundColor in Display

src/ahc_parser/renderer/
    html.py               # Use resolved background color
```

### Pattern 1: Directory Index with Lazy Loading

**What:** Build filename-to-path index on first access, then parse files on demand.

**When to use:** When scanning ~2400 files but only accessing ~300 during a render.

**Example:**
```python
class DirectoryResolver:
    def __init__(self, directory: Path):
        self.directory = directory
        self._gem_index: dict[str, Path] = {}
        self._style_index: dict[str, Path] = {}
        self._index_built = False

    def _build_index(self) -> None:
        if self._index_built:
            return
        for path in self.directory.glob("*.gc.ahc"):
            # Library_CD_Pipe.gc.ahc -> CD_Pipe
            name = path.stem[:-3]  # Remove ".gc"
            # Handle Library_ prefix
            if "_" in name:
                parts = name.split("_", 1)
                # Jefferson_Library_Valve -> Jefferson_Library.Valve
                # Library_CD_Pipe -> Library.CD_Pipe
                self._gem_index[f"{parts[0]}.{parts[1]}"] = path
        # Similar for .sv.ahc
        self._index_built = True
```

### Pattern 2: Adapter Pattern for Resolver Interface

**What:** Make DirectoryResolver compatible with existing GemResolver/StyleResolver interface.

**When to use:** When integrating with existing RenderContext.

**Example:**
```python
class DirectoryGemResolver:
    """Same interface as GemResolver but uses directory."""

    def __init__(self, directory: Path, cache: SessionCache):
        self._dir = directory
        self._cache = cache
        self._index: dict[str, Path] = {}

    def resolve(
        self,
        definition: str,
        res_ctx: ResolutionContext
    ) -> Optional[ResolvedGem]:
        # Same signature as GemResolver.resolve()
        ...
```

### Pattern 3: Reference-to-Filename Mapping

**What:** Map AHC references to actual filesystem paths.

**Critical mapping rules discovered from analysis:**

| Reference Format | File Pattern | Example |
|------------------|--------------|---------|
| `Library.CD_Pipe` | `Library_CD_Pipe.gc.ahc` | Standard library gems |
| `Jefferson_Library.Valve_` | `Jefferson_Library_Valve_.gc.ahc` | Custom library gems |
| `GL.Library.S_PipeColor` | `Library_S_PipeColor.sv.ahc` | StandardValue styles |

**Example:**
```python
def _definition_to_path(self, definition: str) -> Optional[Path]:
    """
    Map definition to file path.

    Definition: Jefferson_Library.Valve_NoControl_
    Filename: Jefferson_Library_Valve_NoControl_.gc.ahc

    Definition: Library.CD_Pipe
    Filename: Library_CD_Pipe.gc.ahc
    """
    # Replace first . with _ for filename
    parts = definition.split(".", 1)
    if len(parts) == 2:
        filename = f"{parts[0]}_{parts[1]}.gc.ahc"
        return self._index.get(filename)
    return None
```

### Anti-Patterns to Avoid

- **Eager loading all files:** Don't parse all 2400 files at startup. Build index of paths only, parse on demand.
- **Separate index per resolver:** Build one shared index, use it for both gems and styles.
- **Hardcoded directory path:** Accept directory as parameter for testability.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| XML parsing | Custom XML parser | lxml + existing parse_element | Already handles all AHC element types |
| Gem resolution | New resolution logic | Existing GemResolver._parse_gemclass pattern | Handles ContainedElements, dimensions |
| Color parsing | New color parser | Existing StyleResolver._extract_value | Handles SolidColorBrush, themes |
| Caching | New cache | Existing SessionCache | Already handles gems and styles |

**Key insight:** The directory resolver is essentially the same logic as database resolver but with `Path.read_text()` instead of `db.query_file() + decompress()`.

## Common Pitfalls

### Pitfall 1: File Naming Convention Mismatch
**What goes wrong:** Definition `Jefferson_Library.Valve_NoControl_` doesn't map to expected file.
**Why it happens:** Multiple underscore characters in both library name and gem name.
**How to avoid:** Map first `.` to `_`, rest stays as-is. File is `Jefferson_Library_Valve_NoControl_.gc.ahc`.
**Warning signs:** Gem resolution returns None for definitions with underscores.

### Pitfall 2: Case Sensitivity on Windows
**What goes wrong:** Index keys don't match lookup keys due to case differences.
**Why it happens:** Windows filesystem is case-insensitive but Python dict is case-sensitive.
**How to avoid:** Normalize to consistent case (recommend: preserve original case, match case-insensitively during lookup).
**Warning signs:** Works in some environments but fails in others.

### Pitfall 3: Background Color Reference Resolution Order
**What goes wrong:** BackgroundColor resolved before DirectoryResolver is available.
**Why it happens:** BackgroundColor is a Display property, not an element property.
**How to avoid:** Parse BackgroundColor reference into Display model, resolve it during HTML template rendering.
**Warning signs:** Background color always uses default instead of resolved value.

### Pitfall 4: Circular Reference in Gems
**What goes wrong:** Gem A contains Gem B which contains Gem A.
**Why it happens:** Legitimate AHC design pattern for recursive components.
**How to avoid:** Reuse existing ResolutionContext cycle detection.
**Warning signs:** Stack overflow or infinite loop during resolution.

## Code Examples

### Directory Index Building
```python
# Source: Codebase analysis of Jefferson export
def _build_index(self) -> None:
    """Build filename -> path index for .gc.ahc and .sv.ahc files."""
    if self._index_built:
        return

    # Index gem class files
    for path in self.directory.glob("*.gc.ahc"):
        # Example: Jefferson_Library_Valve_NoControl_.gc.ahc
        stem = path.stem  # Jefferson_Library_Valve_NoControl_
        # Remove .gc suffix
        stem = stem.rsplit(".", 1)[0] if stem.endswith(".gc") else stem
        self._gem_paths[stem] = path

    # Index standard value files
    for path in self.directory.glob("*.sv.ahc"):
        # Example: Library_S_PipeColor.sv.ahc
        stem = path.stem  # Library_S_PipeColor
        stem = stem.rsplit(".", 1)[0] if stem.endswith(".sv") else stem
        self._style_paths[stem] = path

    self._index_built = True
```

### Definition to Filename Mapping
```python
# Source: Analysis of Manifold_1000.di.ahc Gem references
def _definition_to_filename(definition: str) -> str:
    """
    Convert Gem definition to expected filename stem.

    Examples:
        Jefferson_Library.Valve_NoControl_ -> Jefferson_Library_Valve_NoControl_
        Library.Window_Title -> Library_Window_Title
        Library.CD_ACK_ALL -> Library_CD_ACK_ALL
    """
    # Replace first . with _ to match file naming convention
    return definition.replace(".", "_", 1)
```

### Style Reference to Filename Mapping
```python
# Source: Analysis of StandardValue file naming
def _reference_to_filename(reference: str) -> str:
    """
    Convert GL.Library.* reference to expected filename stem.

    Examples:
        GL.Library.S_PipeColor -> Library_S_PipeColor
        GL.Library.S_DispBackColor -> Library_S_DispBackColor
    """
    # GL.Library.S_Name -> Library_S_Name
    if reference.startswith("GL."):
        return reference[3:].replace(".", "_", 1)
    return reference.replace(".", "_")
```

### Parse Gem from File
```python
# Source: Existing gem_resolver.py pattern
def resolve_gem(self, definition: str, res_ctx: ResolutionContext) -> Optional[ResolvedGem]:
    """Resolve gem definition from directory."""
    # Cycle/depth check
    can_resolve, error_msg = res_ctx.can_resolve(definition)
    if not can_resolve:
        res_ctx.warnings.append(error_msg)
        return None

    # Check cache
    cached = self._cache.get_gem(definition)
    if cached is not None:
        return self._parse_gemclass(cached, definition, res_ctx.push(definition))

    # Build index if needed
    self._build_index()

    # Look up file
    filename = self._definition_to_filename(definition)
    path = self._gem_paths.get(filename)
    if path is None:
        return None

    # Read and parse
    xml_content = path.read_text(encoding="utf-8")
    self._cache.set_gem(definition, xml_content)

    return self._parse_gemclass(xml_content, definition, res_ctx.push(definition))
```

### Display BackgroundColor Parsing
```python
# Source: Analysis of Manifold_1000.di.ahc
# BackgroundColor structure:
# <BackgroundColor>
#   <Reference>GL.Library.S_DispBackColor</Reference>
# </BackgroundColor>

def _parse_display(root, metadata, warnings) -> Display:
    # ... existing parsing ...

    # Parse background color
    bg_elem = root.find("BackgroundColor")
    background_color = None
    if bg_elem is not None:
        ref_elem = bg_elem.find("Reference")
        if ref_elem is not None and ref_elem.text:
            background_color = ref_elem.text.strip()
        else:
            # Could be direct Value
            val_elem = bg_elem.find("Value")
            if val_elem is not None:
                # Parse as ColorValue
                pass

    return Display(
        # ... existing fields ...
        background_color=background_color,
    )
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Database-only resolution | Database + Directory resolution | This phase | Enables loose file export rendering |
| Hardcoded dark theme | Display BackgroundColor support | This phase | Matches original DeltaV colors |

**Current v1.0 state:**
- GemResolver: Database-backed, works with SQLite
- StyleResolver: Database-backed, works with SQLite
- html.py: Uses DEFAULT_BG_COLOR constant

**After this phase:**
- DirectoryGemResolver: File-system backed
- DirectoryStyleResolver: File-system backed
- html.py: Uses Display.background_color if available

## Open Questions

1. **Should DirectoryResolver be a complete replacement or complement to database resolver?**
   - What we know: Jefferson export has all files as loose .ahc files
   - What's unclear: Will we ever have mixed scenarios (some in DB, some on disk)?
   - Recommendation: Make DirectoryResolver independent, let caller choose which to use

2. **How to handle theme selection for StandardValue files with ThemeValues?**
   - What we know: S_DispBackColor has DB, TAN, DG, LB themes plus default Value
   - What's unclear: Which theme should be used by default?
   - Recommendation: Use Value/Value path (default value), same as current StyleResolver

3. **Should we index on startup or on first access?**
   - What we know: ~2400 files, ~589 gems, ~1247 styles
   - What's unclear: Index build time impact
   - Recommendation: Lazy build on first access (same pattern as database session)

## Sources

### Primary (HIGH confidence)
- Codebase analysis: `src/ahc_parser/resolver/gem_resolver.py` - existing resolution patterns
- Codebase analysis: `src/ahc_parser/resolver/style_resolver.py` - style extraction patterns
- Codebase analysis: `samples/Jefferson-FullExport/` - file naming conventions
- Codebase analysis: `samples/Jefferson-FullExport/Manifold_1000.di.ahc` - Gem references, BackgroundColor

### Secondary (MEDIUM confidence)
- File analysis: 589 .gc.ahc files, 1247 .sv.ahc files in Jefferson export
- File analysis: 236 Gem elements in Manifold_1000.di.ahc
- File content: `Library_S_PipeColor.sv.ahc` confirms #FF6B8DAF
- File content: `Library_S_DispBackColor.sv.ahc` confirms #FFE0E2EB default

### Tertiary (LOW confidence)
- None

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - using existing project libraries only
- Architecture: HIGH - following existing resolver patterns
- Pitfalls: HIGH - based on actual file analysis of Jefferson export
- File naming: HIGH - verified against actual export files

**Research date:** 2026-02-05
**Valid until:** 60 days (stable domain, project-specific)
