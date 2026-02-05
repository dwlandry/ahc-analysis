---
phase: 01-foundation
plan: 02
subsystem: parser-infrastructure
tags: [python, dataclasses, xml-parsing, lxml, property-extraction]
dependency-graph:
  requires: [01-01]
  provides: [property_parser, Rectangle, Line, Text, Freeform, DataLink, Image, Triangle, RoundedRectangle, FontValue]
  affects: [01-03, 01-04]
tech-stack:
  added: []
  patterns: [value-reference-pattern, discriminated-union, type-aliases]
key-files:
  created:
    - src/ahc_parser/parser/property_parser.py
    - src/ahc_parser/models/elements.py
  modified:
    - src/ahc_parser/parser/__init__.py
    - src/ahc_parser/models/__init__.py
decisions:
  - id: color-property-tuple
    choice: Return (ColorValue, ref_string) tuple from get_color_property
    rationale: Distinguishes resolved colors from style references without union ambiguity
  - id: segment-points-list
    choice: Store segment points as List[Tuple[int, int]] in EMU
    rationale: Consistent with BaseElement coordinate storage, supports both Line and Freeform
metrics:
  duration: 3 minutes
  completed: 2026-02-05
---

# Phase 01 Plan 02: Property Extraction and Element Models Summary

**One-liner:** Property extraction helpers for AHC Value/Reference patterns, plus typed element dataclasses for all primitive shapes.

## What Was Built

### Property Extraction Helpers

**src/ahc_parser/parser/property_parser.py:**
- `get_property_value`: Core extractor handling Value/Reference patterns
- `get_int_property`: Integer extraction for EMU coordinates/dimensions
- `get_bool_property`: Boolean flag extraction
- `get_str_property`: String value extraction
- `get_color_property`: Color extraction returning (ColorValue, ref) tuple
- `get_segment_points`: Coordinate pair extraction from SegmentCollection

**AHC Property Patterns Handled:**
1. Simple value: `<Width><Value>9525</Value></Width>`
2. Complex value: `<FillColor><Value><SolidColorBrush><Color>#FF0000</Color></SolidColorBrush></Value></FillColor>`
3. Reference: `<FillColor><Reference>GL.Library.S_VesselColor</Reference></FillColor>`

### Primitive Element Models

**src/ahc_parser/models/elements.py:**

| Element | Properties | Notes |
|---------|------------|-------|
| Rectangle | fill_color, line_color, line_thickness | Basic rectangle |
| RoundedRectangle | + corner_radius_x, corner_radius_y | Rounded corners |
| Line | x2, y2, line_color, line_thickness, segment_points | Endpoint or path |
| Triangle | fill_color, line_color, line_thickness | Shape from bbox |
| Freeform | segment_points, is_closed, fill_color, line_color | Arbitrary polygon |
| Text | label, font, foreground, horizontal/vertical_alignment | Static text |
| DataLink | data_source, data_link_type, scale_*, font | Live data binding |
| Image | source_image | External image ref |

**Type Aliases:**
- `ColorProperty = Optional[Union[ColorValue, str]]` - Resolved or reference
- `ThicknessProperty = Optional[Union[int, str]]` - EMU or reference
- `FontProperty = Optional[Union[FontValue, str]]` - Parsed or reference

### Supporting Classes

- `FontValue`: Dataclass for parsed font (family, size, bold, italic)

## Verification Results

All success criteria passed:
- Property extractors handle Value, Reference, and nested SolidColorBrush patterns
- `get_int_property(xml, "X")` returns 8773 for `<X><Value>8773</Value></X>`
- `get_color_property` correctly returns `(None, "GL.Library.S_VesselColor")` for references
- `get_color_property` correctly parses `#FF696969` to ColorValue(a=255, r=105, g=105, b=105)
- All element types have automatic `element_type` discriminator
- All types importable from `src.ahc_parser.models`

## Commits

| Hash | Type | Description |
|------|------|-------------|
| 3a36d50 | feat | Property extraction helpers for AHC XML |
| 6c60d0d | feat | Primitive element model classes |

## Deviations from Plan

None - plan executed exactly as written.

## Decisions Made

1. **Color Property Return Type**
   - Return `(ColorValue, None)` for resolved colors
   - Return `(None, ref_string)` for style references
   - Avoids isinstance checks on Union type

2. **Segment Points Storage**
   - Store as `List[Tuple[int, int]]` in EMU
   - Used by both Line and Freeform elements
   - Consistent with BaseElement coordinate storage

## Next Phase Readiness

**Ready for 01-03:** Property extraction and element models are complete. Next plan can:
- Use property extractors to parse real AHC XML into element dataclasses
- Create element-specific parsers that populate Rectangle, Line, Text, etc.
- Handle style references as strings for later resolution

**No blockers identified.**
