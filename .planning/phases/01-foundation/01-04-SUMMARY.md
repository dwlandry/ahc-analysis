---
phase: 01-foundation
plan: 04
subsystem: parser
tags: [parser, xml, lxml, registry-pattern]

dependency-graph:
  requires: ["01-02", "01-03"]
  provides: ["parse_ahc_file", "parse_ahc_string", "element_handlers"]
  affects: ["02-*"]

tech-stack:
  added: []
  patterns: ["registry pattern", "recursive descent parsing"]

key-files:
  created:
    - src/ahc_parser/parser/element_handlers.py
    - src/ahc_parser/parser/xml_parser.py
    - tests/__init__.py
    - tests/test_parser.py
  modified:
    - src/ahc_parser/parser/__init__.py
    - src/ahc_parser/__init__.py

decisions:
  - id: huge_tree_mode
    choice: "Enable huge_tree=True in lxml parser"
    rationale: "Some AHC files (e.g., FS_S006.di.ahc at 39MB) have very large text nodes"

metrics:
  duration: 4m 21s
  completed: 2026-02-05
---

# Phase 01 Plan 04: Parser Implementation Summary

Registry-pattern parser that converts AHC XML files into structured Python data models, supporting all 5 document types.

## What Was Built

### Element Handler Registry (`element_handlers.py`)
- **Registry pattern** with `@register_handler` decorator for clean dispatch
- **Shape handlers:** Rectangle, RoundedRectangle, Line, Triangle, Freeform
- **Text handlers:** Text, DataLink, Image
- **Container handlers:** Group (with Children), Gem (with ContainedElements and GemPropertyValues)
- **Unknown fallback:** Creates UnknownElement with warning, captures raw properties

### Main XML Parser (`xml_parser.py`)
- `parse_ahc_file(path)` - Parse from file path
- `parse_ahc_string(xml)` - Parse from string content
- **Document types supported:**
  - Display (.di) - Main process graphics
  - GemClass (.gc) - Reusable component definitions
  - StandardValue (.sv) - Shared style definitions
  - ContextualDisplay (.cd) - Context-bound control displays
  - LayoutTemplate (.lot) - Display layout templates
- **Schema version validation** - Warns for non-14.3.x versions
- **Metadata extraction** - LastEditUser, LastEditTime
- **Title/Description parsing** - From LanguageValues structure

### Integration Tests (`test_parser.py`)
18 tests covering:
- All 5 document type parsing
- Color handling (references and direct values)
- Coordinate preservation (EMU)
- Warning collection
- Edge cases (malformed XML, empty elements, missing properties)
- Nested group structures

## Parser Architecture

```
parse_ahc_file(path)
    |
    v
etree.parse(path, huge_tree=True)
    |
    v
_parse_root(root, source, warnings)
    |
    +-- _parse_metadata(root)
    +-- _get_title(root)
    +-- _get_description(root)
    +-- _parse_contained_elements(root, warnings)
           |
           v
        parse_element(elem, warnings)  <-- Registry dispatch
           |
           +-- _handlers.get(elem.tag)  -> registered handler
           +-- OR _parse_unknown(elem, warnings)
```

## Test Results

```
tests/test_parser.py::TestParseDisplay::test_parse_blend_overview PASSED
tests/test_parser.py::TestParseDisplay::test_parse_blend_control PASSED
tests/test_parser.py::TestParseGemClass::test_parse_reactor_vessel PASSED
tests/test_parser.py::TestParseGemClass::test_parse_small_test PASSED
tests/test_parser.py::TestParseStandardValue::test_parse_ack_label PASSED
tests/test_parser.py::TestParseContextualDisplay::test_parse_control_display PASSED
tests/test_parser.py::TestParseLayoutTemplate::test_parse_layout_template PASSED
tests/test_parser.py::TestColorParsing::test_reference_colors PASSED
tests/test_parser.py::TestColorParsing::test_direct_colors PASSED
tests/test_parser.py::TestCoordinates::test_emu_preserved PASSED
tests/test_parser.py::TestCoordinates::test_conversion_to_pixels PASSED
tests/test_parser.py::TestWarnings::test_no_errors_on_valid_files PASSED
tests/test_parser.py::TestWarnings::test_unknown_elements_generate_warnings PASSED
tests/test_parser.py::TestEdgeCases::test_malformed_xml_raises_error PASSED
tests/test_parser.py::TestEdgeCases::test_empty_contained_elements PASSED
tests/test_parser.py::TestEdgeCases::test_missing_optional_properties PASSED
tests/test_parser.py::TestEdgeCases::test_unexpected_schema_version_warning PASSED
tests/test_parser.py::TestNestedStructures::test_nested_groups PASSED

============================= 18 passed in 0.32s ==============================
```

## Sample File Results

| File | Type | Elements | Warnings |
|------|------|----------|----------|
| BLEND03_CONTROL.di.ahc | Display | 406 | 30 |
| BLEND03_OVERVIEW.di.ahc | Display | 422 | 8 |
| BLEND04_OVERVIEW.di.ahc | Display | 421 | 8 |
| FS_S006.di.ahc | Display | 37 | 0 |
| Library_REACTOR_VESSEL4.gc.ahc | GemClass | 17 | 2 |
| Library_S_Ack.sv.ahc | StandardValue | 0 | 0 |
| PCSD_AO_SOFT_FP_v01.cd.ahc | ContextualDisplay | 28 | 0 |
| Library_Single_16_10.lot.ahc | LayoutTemplate | 3 | 3 |
| small_test.ahc | GemClass | 1 | 0 |

Warnings are for unknown element types (expected behavior).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Enable huge_tree mode for large files**
- **Found during:** Task 3 test execution
- **Issue:** FS_S006.di.ahc (39MB) has huge text nodes that exceed lxml default limits
- **Fix:** Added `etree.XMLParser(huge_tree=True)` to both parse_ahc_file and parse_ahc_string
- **Files modified:** src/ahc_parser/parser/xml_parser.py
- **Commit:** 7fd0c0e

## Limitations / Known Issues

1. **Unknown element types:** Some element types not yet handled (warnings generated):
   - Ellipse
   - Canvas
   - ContentControl
   - These can be added as handlers in Phase 2 if needed

2. **Font parsing:** Currently stores font as reference string only, not resolved FontValue

3. **Animation parsing:** Has_visibility_animation flag detected, but animation details not parsed

4. **GemPropertyValues:** Basic parsing implemented, but complex value types may need refinement

## Phase 1 Complete

With this plan complete, Phase 1 Foundation is finished. All success criteria met:

- [x] Parse any AHC file and get structured data model
- [x] See extracted element properties match source file values
- [x] EMU coordinates convert to pixels without drift
- [x] ARGB colors convert correctly to web RGBA format
- [x] Parser handles unknown elements gracefully with warnings
- [x] Schema version extracted and warnings issued for unexpected versions

## Next Phase Readiness

**Ready for Phase 2: Basic Rendering**

Prerequisites met:
- Structured data models for all element types
- Working parser for all document types
- Color and coordinate converters
- Test coverage for parser functionality

Phase 2 focus:
- SVG renderer for shapes (Rectangle, Line, Freeform, etc.)
- Basic coordinate transformation
- Color application (both direct and referenced)
