---
phase: 06-directory-based-resolution
plan: 02
subsystem: renderer
tags: [background-color, display, directory-resolution, html]

dependency_graph:
  requires: [06-01]
  provides: [display-background-color, render-with-directory]
  affects: [07-batch-directory]

tech_stack:
  added: []
  patterns: [directory-resolver-integration]

key_files:
  created:
    - tests/test_parser.py (TestDisplayBackgroundColor class)
    - tests/test_renderer.py (TestDirectoryBasedRendering class)
  modified:
    - src/ahc_parser/models/documents.py
    - src/ahc_parser/parser/xml_parser.py
    - src/ahc_parser/renderer/html.py
    - src/ahc_parser/renderer/context.py

decisions:
  - id: background-color-field
    choice: "Add background_color as Optional[str] to Display model"
    reason: "Stores GL.Library.* reference string for lazy resolution during render"

metrics:
  duration: "5 min"
  completed: "2026-02-05"
---

# Phase 06 Plan 02: Display BackgroundColor and Directory Rendering Summary

**One-liner:** Display.background_color parsed from XML, render_display_with_directory() resolves to light blue-gray (#E0E2EB) via DirectoryStyleResolver.

## What Was Built

### Display Model Enhancement
- Added `background_color: Optional[str]` field to Display dataclass
- Field stores GL.Library.* reference string (e.g., "GL.Library.S_DispBackColor")
- Supports both Reference and direct Value extraction from XML

### Parser Updates
- Enhanced `_parse_display()` in xml_parser.py to extract BackgroundColor element
- Handles both `<Reference>` and `<Value>` child elements
- Manifold_1000.di.ahc correctly parses to "GL.Library.S_DispBackColor"

### Renderer Integration
- Added `directory_resolver` field to RenderContext for filesystem-based resolution
- Created `render_display_with_directory()` function in html.py
- Resolves background color via DirectoryStyleResolver before template render
- Generates HTML with resolved color instead of hardcoded dark theme

### Test Coverage
- TestDisplayBackgroundColor (3 tests): Reference, None, direct value parsing
- TestDirectoryBasedRendering (2 tests): Resolution success and fallback

## Commits

| Commit | Type | Description |
|--------|------|-------------|
| 0ec9caa | feat | Add Display.background_color field and parser |
| 9997a47 | feat | Add render_display_with_directory() function |
| 29e0dcc | test | Add background color parsing and rendering tests |

## Verification Results

**Background Color Resolution:**
- Manifold_1000.di.ahc parses with `background_color="GL.Library.S_DispBackColor"`
- DirectoryStyleResolver finds Library_S_DispBackColor.sv.ahc
- Resolves to #FFE0E2EB (ARGB) -> rgba(224, 226, 235, 1.0) (CSS)
- HTML `--bg-color` now shows light blue-gray instead of dark theme

**Test Results:**
- All 131 tests pass (excluding pre-existing test_cli.py import issue)
- 5 new tests added (3 parser, 2 renderer)

## Key Technical Details

### BackgroundColor XML Structure
```xml
<Display Name="Manifold_1000" ...>
  <BackgroundColor>
    <Reference>GL.Library.S_DispBackColor</Reference>
  </BackgroundColor>
</Display>
```

### render_display_with_directory() Flow
1. Create DirectoryResolver from directory path
2. Create DirectoryStyleResolver and DirectoryGemResolver
3. Build RenderContext with resolvers
4. Render display to SVG
5. Resolve background_color reference via style_resolver
6. Inject resolved color into HTML template
7. Write HTML and manifest

### Color Resolution Path
```
GL.Library.S_DispBackColor
    -> _reference_to_filename -> "Library_S_DispBackColor"
    -> DirectoryResolver index lookup -> Library_S_DispBackColor.sv.ahc
    -> Parse XML, extract #FFE0E2EB from SolidColorBrush/Color
    -> parse_color -> ColorValue(r=224, g=226, b=235, a=255)
    -> to_css_rgba() -> "rgba(224, 226, 235, 1.0)"
```

## Deviations from Plan

None - plan executed exactly as written.

## Files Modified

| File | Changes |
|------|---------|
| src/ahc_parser/models/documents.py | +1 line: background_color field |
| src/ahc_parser/parser/xml_parser.py | +15 lines: BackgroundColor parsing |
| src/ahc_parser/renderer/context.py | +3 lines: directory_resolver field |
| src/ahc_parser/renderer/html.py | +80 lines: render_display_with_directory() |
| tests/test_parser.py | +26 lines: TestDisplayBackgroundColor |
| tests/test_renderer.py | +45 lines: TestDirectoryBasedRendering |

## Next Phase Readiness

Phase 06 complete. Ready for Phase 07 (batch directory processing) if planned.

**v1.1 Gaps Remaining:**
- GL.Library.* style references in elements (not just background) - requires integrating DirectoryStyleResolver into element rendering
- Circular reference handling (gems referencing themselves) - existing but produces many warnings
- Display-to-display navigation with directory exports
