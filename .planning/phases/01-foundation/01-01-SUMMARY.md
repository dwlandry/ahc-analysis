---
phase: 01-foundation
plan: 01
subsystem: core-infrastructure
tags: [python, dataclasses, emu, argb, project-setup]
dependency-graph:
  requires: []
  provides: [BaseElement, ColorValue, parse_color, emu_to_pixels, ParseWarning, ParseResult]
  affects: [01-02, 01-03, 01-04]
tech-stack:
  added: [lxml]
  patterns: [dataclasses, discriminated-union]
key-files:
  created:
    - pyproject.toml
    - src/ahc_parser/__init__.py
    - src/ahc_parser/errors.py
    - src/ahc_parser/models/__init__.py
    - src/ahc_parser/models/base.py
    - src/ahc_parser/parser/__init__.py
    - src/ahc_parser/converters/__init__.py
    - src/ahc_parser/converters/coordinates.py
    - src/ahc_parser/converters/colors.py
  modified: []
decisions:
  - id: coordinate-storage
    choice: Store EMU as integers, convert at output
    rationale: Preserves precision, avoids floating point accumulation errors
  - id: color-format
    choice: Parse ARGB (#AARRGGBB) to ColorValue dataclass
    rationale: AHC uses ARGB, web uses RGBA - structured conversion prevents errors
metrics:
  duration: 4 minutes
  completed: 2026-02-05
---

# Phase 01 Plan 01: Project Setup and Core Types Summary

**One-liner:** Python package structure with EMU/pixel conversion and ARGB color parsing using dataclasses.

## What Was Built

### Project Infrastructure
- `pyproject.toml` with Python >=3.10, lxml>=5.0.0 dependency, pytest dev dependency
- Package structure: `src/ahc_parser/` with models/, parser/, converters/ subdirectories
- Public API re-exported from package root for clean imports

### Base Data Model
- `BaseElement` dataclass: name, element_type (discriminator), x, y, width, height
- All coordinates stored as EMU integers (English Metric Units) for precision
- Type discriminator pattern established for future element types

### Coordinate Conversion
- `emu_to_pixels(emu: int) -> int`: Converts EMU to pixels at 96 DPI
- `emu_to_pixels_float(emu: int) -> float`: For SVG precision
- Constants: `EMU_PER_INCH = 914400`, `EMU_PER_PIXEL = 9525`

### Color Conversion
- `ColorValue` dataclass: a, r, g, b (0-255 each)
- `parse_color(color_str: str) -> Optional[ColorValue]`: Parses #AARRGGBB and #RRGGBB
- `ColorValue.to_css_rgba()`: Converts to web rgba() format
- `ColorValue.to_css_hex()`: Converts to #RRGGBBAA format

### Error Types
- `ParseWarning`: file_path, line_number, message, severity, element_name
- `ParseResult`: document, warnings, schema_version, has_errors property
- `WarningSeverity`: INFO, WARNING, ERROR enum
- `ParseError`: Fatal exception for malformed XML

## Verification Results

All success criteria passed:
- `emu_to_pixels(914400)` returns 96 (1 inch = 96 pixels at 96 DPI)
- `parse_color("#FF0000FF")` returns `ColorValue(a=255, r=0, g=0, b=255)` (opaque blue)
- `ColorValue.to_css_rgba()` produces valid CSS: `rgba(0, 0, 255, 1.0)`
- All types importable from `src.ahc_parser`

## Commits

| Hash | Type | Description |
|------|------|-------------|
| b1645af | chore | Project setup and directory structure |
| 414d7c3 | feat | Base model classes and error types |
| 937ad00 | feat | Coordinate and color converters |

## Deviations from Plan

None - plan executed exactly as written.

## Decisions Made

1. **EMU Storage as Integers**
   - Store all coordinates as integers in EMU
   - Convert to pixels only at render time
   - Prevents floating point precision loss across complex drawings

2. **ARGB Color Parsing Pattern**
   - Parse hex string immediately into structured ColorValue
   - Never pass raw hex strings to CSS
   - Structured conversion prevents alpha/color channel mixups

## Next Phase Readiness

**Ready for 01-02:** The base types are in place. Next plan can:
- Import `BaseElement` to extend for specific element types (Rectangle, Line, Text)
- Use `ColorValue` for fill/line color properties
- Use `emu_to_pixels` for rendering

**No blockers identified.**
