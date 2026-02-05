---
phase: 02-basic-rendering
plan: 01
subsystem: renderer
tags: [svg, rendering, infrastructure, coordinates, colors]

dependency-graph:
  requires:
    - 01-01 (converters/coordinates.py - emu_to_pixels_float)
    - 01-02 (converters/colors.py - ColorValue)
  provides:
    - RenderContext for coordinate conversion and state
    - Renderer registry pattern for element dispatch
    - Industrial HMI default styles
  affects:
    - 02-02 (primitive element renderers will use registry)
    - 02-03 (HTML generator will use styles)
    - 02-04 (display renderer will use context)

tech-stack:
  added:
    - svg.py>=1.4.0 (SVG element generation)
    - jinja2>=3.0.0 (HTML templating)
  patterns:
    - Registry pattern for renderer dispatch (mirrors parser)
    - Context object for state threading
    - Dataclass for immutable configuration

file-tracking:
  created:
    - src/ahc_parser/renderer/__init__.py
    - src/ahc_parser/renderer/context.py
    - src/ahc_parser/renderer/registry.py
    - src/ahc_parser/renderer/styles.py
  modified:
    - pyproject.toml

decisions:
  - id: renderer-registry-pattern
    choice: "Registry with @register_renderer decorator"
    rationale: "Mirrors Phase 1 parser pattern for consistency"
  - id: context-offset-accumulation
    choice: "Child contexts accumulate pixel offsets"
    rationale: "Enables nested group transforms without recomputing"
  - id: color-reference-handling
    choice: "GL./Gem. refs log warning, return default"
    rationale: "Graceful degradation, defer resolution to Phase 3"
  - id: industrial-theme-colors
    choice: "Dark blue-gray background (#1a1a2e), green data (#00FF00)"
    rationale: "Control room aesthetic per HMI conventions"

metrics:
  duration: "2.7 min"
  completed: "2026-02-05"
---

# Phase 02 Plan 01: Renderer Infrastructure Summary

**One-liner:** Registry-based renderer framework with RenderContext for EMU conversion, nested group offset accumulation, and industrial HMI color defaults.

## What Was Built

### RenderContext (context.py)
Carries rendering state through the call chain:
- `to_pixels(emu)` - Convert EMU to float pixels (wraps Phase 1 converter)
- `to_position(emu_x, emu_y)` - Convert and apply accumulated offset
- `child_context(group_x, group_y)` - Create nested context with offset accumulation
- `resolve_color(color, default)` - Resolve ColorValue/strings/refs to CSS

Key design: Child contexts share the parent's warnings list for unified warning collection across nested rendering.

### Renderer Registry (registry.py)
Dispatch mechanism mirroring Phase 1 parser pattern:
- `@register_renderer(element_type)` - Decorator to register handlers
- `render_element(element, ctx)` - Dispatch to appropriate renderer
- `_render_unknown(element, ctx)` - Fallback for unregistered types
- `get_registered_renderers()` - Introspection for debugging

Unknown elements render as dashed red rectangles with type label.

### Default Styles (styles.py)
Industrial HMI theme constants:
- `DEFAULT_BG_COLOR = "#1a1a2e"` - Dark blue-gray background
- `DEFAULT_ACCENT_COLOR = "#16213e"` - Container accent
- `DEFAULT_TEXT_COLOR = "#eaeaea"` - Light gray text
- `DEFAULT_DATA_COLOR = "#00FF00"` - HMI green for data values
- `DEFAULT_WARNING_COLOR = "#e94560"` - Red for errors
- Font families and default sizes

### Dependencies Added
- svg.py>=1.4.0 - Type-safe SVG generation
- jinja2>=3.0.0 - HTML templating (for future HTML generator)

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Registry pattern | @register_renderer decorator | Mirrors Phase 1 parser for consistency |
| Context offset accumulation | Pixel offsets in child contexts | Simplifies nested group rendering |
| Color reference handling | Log warning, return default | Graceful degradation, Phase 3 resolution |
| Industrial theme | Dark background, green data | Control room aesthetic |
| Unknown element handling | Dashed red rectangle placeholder | Visual indication without render failure |

## Deviations from Plan

None - plan executed exactly as written.

## Verification Results

All verification criteria passed:
1. All imports work via public API
2. EMU 9525 converts to 1.0 pixel
3. Child context correctly accumulates offsets
4. Color resolution handles ColorValue, GL./Gem. refs, CSS strings, None
5. Default industrial theme colors defined

## Commits

| Hash | Type | Description |
|------|------|-------------|
| 6174fe4 | chore | Add svg.py and jinja2 dependencies |
| 5c5a3ed | feat | Create RenderContext with coordinate conversion |
| f754891 | feat | Create renderer registry and default styles |

## Next Phase Readiness

Ready for Plan 02-02 (Primitive Renderers):
- Registry accepts new renderers via @register_renderer
- RenderContext provides all needed coordinate conversion
- Default styles available for consistent theming

## Files Reference

```
src/ahc_parser/renderer/
  __init__.py      # Public API exports
  context.py       # RenderContext class
  registry.py      # @register_renderer, render_element
  styles.py        # DEFAULT_* constants
```

Public API:
```python
from ahc_parser.renderer import (
    RenderContext,
    render_element,
    register_renderer,
    get_registered_renderers,
    DEFAULT_BG_COLOR,
    DEFAULT_DATA_COLOR,
    # ... other style constants
)
```
