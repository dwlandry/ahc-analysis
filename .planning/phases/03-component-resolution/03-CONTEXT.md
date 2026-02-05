# Phase 3: Component Resolution - Context

**Gathered:** 2026-02-05
**Status:** Ready for planning

<domain>
## Phase Boundary

Resolve Gem component references from SQLite database with graceful degradation. This phase enables Displays containing Gems to render their component graphics instead of placeholders. Also resolves GL.Library.* style references from SharedValue files.

**Not in scope:** Navigation links (Phase 4), live data binding (v2), Button/Image element rendering beyond Gem resolution.

</domain>

<decisions>
## Implementation Decisions

### Gem Resolution Behavior

- **Lookup strategy**: Query database by filename pattern (e.g., `%REACTOR_VESSEL4.gc.ahc`)
  - sha256_original column contains full path with filename
  - Extract definition name from Gem element, match against filename portion
  - Example: Definition "Library.REACTOR_VESSEL4" → search for "%REACTOR_VESSEL4.gc.ahc"
- **Missing Gem handling**: Render dashed placeholder rectangle with Gem name label
  - Consistent with existing UnknownElement rendering style
  - Red dashed border, semi-transparent fill, centered label "[Gem: NAME]"
  - Log warning and add to unresolved manifest
- **Depth limit**: Maximum 10 levels of Gem nesting
  - Gems can contain other Gem references
  - At depth limit, render placeholder instead of recursing
  - Log warning: "Gem nesting depth exceeded for [NAME]"
- **Circular reference detection**: Track resolution stack during recursive resolution
  - If Gem definition already in stack, render placeholder
  - Log warning: "Circular Gem reference detected: [PATH]"

### Style Reference Handling

- **GL.Library.* resolution**: Look up SharedValue files by name pattern
  - "GL.Library.S_VesselColor" → search "%S_VesselColor.sv.ahc"
  - Parse StandardValue XML to extract actual value
- **Value types supported**:
  - Color: Extract from `<SolidColorBrush><Color>` → ColorValue
  - Numeric (LineThickness): Extract from `<Value>` → integer
  - Font: Extract from `<Font>` → FontValue
- **Theme handling**: Use default theme value (from `<Value>` not `<ThemeValue>`)
  - SharedValues have theme variants (DB, TAN, DG, etc.)
  - Claude's discretion which theme to use; default is simplest
- **Fallback for unresolved**: Keep existing Phase 1/2 defaults
  - Already have sensible hardcoded defaults for colors and thicknesses
  - Log warning and add to manifest
- **Caching strategy**: Cache resolved SharedValues in memory during single render
  - Same style referenced multiple times across Gems
  - Cache keyed by reference string (e.g., "GL.Library.S_VesselColor")

### Dependency Manifest

- **Format**: JSON file alongside HTML output
  - `{display_name}_manifest.json` for each rendered display
- **Content structure**:
  ```json
  {
    "display": "BLEND03_OVERVIEW",
    "resolved": {
      "gems": ["Library.REACTOR_VESSEL4", ...],
      "styles": ["GL.Library.S_VesselColor", ...]
    },
    "unresolved": {
      "gems": [{"name": "Missing.Component", "reason": "not found in database"}],
      "styles": [{"ref": "GL.Custom.Unknown", "reason": "not found"}]
    },
    "warnings": ["Gem nesting depth exceeded for X", ...]
  }
  ```
- **Output location**: Same directory as HTML output
- **Generation**: Always generate, even if no unresolved items

### Database Access Patterns

- **Connection handling**: Single connection per render session
  - Open at start of render, close when complete
  - Context manager pattern for automatic cleanup
- **Loading strategy**: Lazy loading per Gem
  - Query and decompress GemClass only when first referenced
  - Cache decompressed content in memory for session
- **Decompression**: zstd streaming reader
  - Database stores zstd-3 compressed content
  - Use `zstd.ZstdDecompressor().stream_reader()` for unknown content size
- **Error recovery**:
  - Database connection failure: Render all Gems as placeholders, log error
  - Decompression failure: Render specific Gem as placeholder, continue
  - Parse failure: Render specific Gem as placeholder, continue
  - Never crash renderer due to database issues

### Claude's Discretion

- Exact cache implementation details (dict vs LRU)
- Database query optimization (single query vs per-Gem)
- SharedValue theme selection (default vs specific theme)
- Manifest file formatting (compact vs pretty JSON)
- Warning message verbosity

</decisions>

<specifics>
## Specific Ideas

- Database schema: `compressed_files` table with `sha256_original` (path), `algo`, `data` columns
- File path format: `\\CFS19\...\Library_REACTOR_VESSEL4.gc.ahc`
- SharedValue structure: `<StandardValue>` root with `<Value>` and `<ThemeValues>` children
- GemClass structure: `<GemClass>` root with `<ContainedElements>` children
- Gem in Display: `<Gem Definition="PCSD_PAS.PCSD_AnalogInfo_v01_">` with `<Variables>` for overrides
- Existing patterns: Registry-based dispatch, RenderContext for state, warnings list

</specifics>

<deferred>
## Deferred Ideas

- Theme switching support (select DB/TAN/DG/MOT/etc.) — future enhancement
- SharedValue file watching for development — out of scope
- Gem variable binding to parent context — v2 with live data
- Database connection pooling — not needed for single-file rendering

</deferred>

---

*Phase: 03-component-resolution*
*Context gathered: 2026-02-05*
