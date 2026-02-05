# Roadmap: AHC-to-HTML5 Converter

## Overview

This project transforms DeltaV Live AHC graphics files into professional HTML5 representations through a four-phase pipeline: establish parsing and coordinate foundations, render basic shapes and text to SVG, resolve complex component references from the database, then integrate batch processing and navigation for production use. Each phase delivers independently verifiable capabilities, with Phase 2 producing visible end-to-end output and Phase 3 unlocking realistic industrial graphics.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Foundation** - Parser, coordinate system, and color conversion infrastructure
- [x] **Phase 2: Basic Rendering** - Shape and text rendering to SVG/HTML5 output
- [x] **Phase 3: Component Resolution** - Gem resolution from database with cycle detection
- [x] **Phase 4: Integration** - Batch processing, navigation links, and CLI polish

## Phase Details

### Phase 1: Foundation
**Goal**: Establish core infrastructure for parsing AHC files and converting coordinates/colors
**Depends on**: Nothing (first phase)
**Requirements**: PARS-01, PARS-02, PARS-03, PARS-04, CORD-01, CORD-02, STYL-01, STYL-02, STYL-03
**Success Criteria** (what must be TRUE):
  1. User can parse any AHC file (Display, GemClass, SharedValue, ControlDisplay) and get a structured data model
  2. User can see extracted element properties (position, size, colors) match source file values
  3. EMU coordinates convert to pixel positions without visual alignment drift
  4. ARGB hex colors convert correctly to web RGBA format (alpha preserved)
**Plans**: 4 plans in 3 waves

Plans:
- [x] 01-01-PLAN.md — Core infrastructure (setup, base models, converters)
- [x] 01-02-PLAN.md — Property extraction + primitive element models
- [x] 01-03-PLAN.md — Container models + document models
- [x] 01-04-PLAN.md — Element handlers + main parser + tests

### Phase 2: Basic Rendering
**Goal**: Render primitive elements to professional-looking SVG embedded in HTML5
**Depends on**: Phase 1
**Requirements**: REND-01, REND-02, REND-03, REND-04, REND-05, REND-06, REND-07, CORD-03, OUTP-01, OUTP-02, DATA-01, DATA-02, DATA-03
**Success Criteria** (what must be TRUE):
  1. User can convert an AHC Display file and view it in a browser as a self-contained HTML5 file
  2. Rectangles, rounded rectangles, lines, triangles, and freeform paths render with correct fill/stroke
  3. Text elements display with appropriate fonts, colors, and positioning
  4. Nested Group containers render children in correct z-order
  5. Data-bound elements show placeholder values (structure preserved for future OPC integration)
**Plans**: 5 plans in 4 waves

Plans:
- [x] 02-01-PLAN.md — Renderer infrastructure (context, registry, styles, dependencies)
- [x] 02-02-PLAN.md — Shape renderers (Rectangle, RoundedRectangle, Line, Triangle, Freeform)
- [x] 02-03-PLAN.md — Text and DataLink renderers with placeholders
- [x] 02-04-PLAN.md — Container rendering (Group, Unknown) and HTML output
- [x] 02-05-PLAN.md — Integration tests and visual verification

### Phase 3: Component Resolution
**Goal**: Resolve Gem component references from SQLite database with graceful degradation
**Depends on**: Phase 2
**Requirements**: PARS-05, PARS-06, PARS-07, REND-08, REND-09, STYL-04, OUTP-03
**Success Criteria** (what must be TRUE):
  1. User can convert displays containing Gem references and see resolved component graphics
  2. Compressed database content decompresses correctly (zstd-3 format)
  3. Circular or deeply nested Gem references render as placeholders without crashing
  4. GL.Library.* style references resolve to concrete values from SharedValue files
  5. User receives a manifest listing all unresolved dependencies (missing Gems, styles)
**Plans**: 6 plans in 4 waves

Plans:
- [x] 03-01-PLAN.md — Database infrastructure (connection, query, decompress, cache)
- [x] 03-02-PLAN.md — Style resolution (GL.Library.* from SharedValue files)
- [x] 03-03-PLAN.md — Gem resolution (GemClass lookup with cycle/depth protection)
- [x] 03-04-PLAN.md — Renderer integration (RenderContext + Gem renderer)
- [x] 03-05-PLAN.md — Manifest generation and HTML pipeline integration
- [x] 03-06-PLAN.md — Tests and visual verification checkpoint

### Phase 4: Integration
**Goal**: Production-ready CLI with batch processing, navigation, and professional polish
**Depends on**: Phase 3
**Requirements**: STYL-05, NAVG-01, NAVG-02, NAVG-03, OUTP-04, OUTP-05, OUTP-06
**Success Criteria** (what must be TRUE):
  1. User can convert a directory of AHC files in a single command with progress feedback
  2. OpenDisplayByName interactions convert to working HTML anchor links between displays
  3. Missing navigation targets handled gracefully (link to placeholder or disabled)
  4. Output has consistent industrial theme suitable for executive presentations
  5. CLI provides clear file/directory input options and useful error messages
**Plans**: 5 plans in 3 waves

Plans:
- [x] 04-01-PLAN.md — Navigation parsing (OpenDisplayByName, nav_target extraction)
- [x] 04-02-PLAN.md — Navigation rendering (anchor links, disabled styling)
- [x] 04-03-PLAN.md — CLI infrastructure (Click, entry point, options)
- [x] 04-04-PLAN.md — Batch processing (progress bar, shared session)
- [x] 04-05-PLAN.md — Integration tests and visual verification checkpoint

## Progress

**Execution Order:**
Phases execute in numeric order: 1 -> 2 -> 3 -> 4

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation | 4/4 | Complete | 2026-02-05 |
| 2. Basic Rendering | 5/5 | Complete | 2026-02-05 |
| 3. Component Resolution | 6/6 | Complete | 2026-02-05 |
| 4. Integration | 5/5 | Complete | 2026-02-05 |

---
*Roadmap created: 2026-02-04*
*Depth: comprehensive*
*Coverage: 36/36 v1 requirements mapped*
