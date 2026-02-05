# Requirements: AHC-to-HTML5 Converter

**Defined:** 2026-02-04
**Core Value:** Reliably convert AHC files to visually impressive HTML5 graphics that convey industrial process information without requiring DeltaV software.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Parsing

- [x] **PARS-01**: Parse AHC XML files into structured data model (Display, ContainedElements, properties)
- [x] **PARS-02**: Handle all AHC file types: Display (.di), GemClass (.gc), SharedValue (.sv), ControlDisplay (.cd)
- [x] **PARS-03**: Extract element properties: position (X, Y), size (Width, Height), colors, styles
- [x] **PARS-04**: Parse nested structures (Group with Children, Gem with contained elements)
- [x] **PARS-05**: Query SQLite database for GemClass definitions by Definition path
- [x] **PARS-06**: Decompress zstd-3 compressed content from database
- [x] **PARS-07**: Detect and handle circular Gem references without stack overflow

### Rendering

- [x] **REND-01**: Render Rectangle elements with fill, stroke, position, size
- [x] **REND-02**: Render RoundedRectangle elements with corner radius
- [x] **REND-03**: Render Line elements with stroke properties
- [x] **REND-04**: Render Triangle elements
- [x] **REND-05**: Render Freeform elements (SegmentCollection -> SVG path commands)
- [x] **REND-06**: Render Text elements with font, color, and positioning
- [x] **REND-07**: Render nested Group containers with children in correct z-order
- [x] **REND-08**: Render Gem instances by resolving and inlining their definitions
- [x] **REND-09**: Display placeholder graphics for unresolved Gem references

### Coordinate System

- [x] **CORD-01**: Convert EMU coordinates to pixels (914400 EMUs = 1 inch, 96 DPI assumed)
- [x] **CORD-02**: Maintain coordinate precision to prevent visual alignment drift
- [x] **CORD-03**: Apply element transformations (rotation, scale if present)

### Styling

- [x] **STYL-01**: Parse hex color values (#FFFFFFFF ARGB format)
- [x] **STYL-02**: Convert ARGB colors to web RGBA format
- [x] **STYL-03**: Provide sensible default values for unresolved GL.Library.* style references
- [x] **STYL-04**: Resolve GL.Library.* references from SharedValue files in database
- [x] **STYL-05**: Apply consistent industrial theme styling (dark background, professional appearance)

### Navigation

- [x] **NAVG-01**: Parse OpenDisplayByName interaction definitions
- [x] **NAVG-02**: Generate HTML anchor links between related displays
- [x] **NAVG-03**: Handle missing target displays gracefully (link to placeholder or skip)

### Output

- [x] **OUTP-01**: Generate single self-contained HTML5 file per display (inline SVG and CSS)
- [x] **OUTP-02**: Produce valid, well-formed HTML5 that renders consistently across browsers
- [x] **OUTP-03**: Generate manifest of unresolved dependencies (missing Gems, styles, displays)
- [x] **OUTP-04**: Support batch processing of multiple AHC files
- [x] **OUTP-05**: Provide CLI interface with file/directory input options
- [x] **OUTP-06**: Display progress indicators during batch processing

### Data Binding (Placeholder)

- [x] **DATA-01**: Parse DataLink elements and data binding expressions
- [x] **DATA-02**: Display placeholder values for data-bound elements
- [x] **DATA-03**: Preserve data binding structure in output for future OPC integration

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Live Data Integration

- **LIVE-01**: Connect to OPC server for real-time data
- **LIVE-02**: Update data-bound elements with live values
- **LIVE-03**: Handle connection failures gracefully

### Animation

- **ANIM-01**: Parse MethodUsageAnimation definitions
- **ANIM-02**: Implement visibility animations based on data expressions
- **ANIM-03**: Implement color animations based on data expressions

### Advanced Rendering

- **ADVR-01**: Render Arc elements with StartAngle/EndAngle
- **ADVR-02**: Render Image elements with external image references
- **ADVR-03**: Render Button elements with click interactions

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Real-time data editing | Read-only viewer, not HMI runtime |
| Multi-format input | AHC only, not FHX or other formats |
| Mobile-optimized output | Desktop/presentation focus for v1 |
| User authentication | Internal tool, not deployed publicly |
| Pixel-perfect DeltaV match | Functionally equivalent with modern styling |
| Trend/chart rendering | Complex feature, defer to v2+ |
| Alarm integration | Requires live data, defer to v2+ |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| PARS-01 | Phase 1 | Complete |
| PARS-02 | Phase 1 | Complete |
| PARS-03 | Phase 1 | Complete |
| PARS-04 | Phase 1 | Complete |
| PARS-05 | Phase 3 | Complete |
| PARS-06 | Phase 3 | Complete |
| PARS-07 | Phase 3 | Complete |
| REND-01 | Phase 2 | Complete |
| REND-02 | Phase 2 | Complete |
| REND-03 | Phase 2 | Complete |
| REND-04 | Phase 2 | Complete |
| REND-05 | Phase 2 | Complete |
| REND-06 | Phase 2 | Complete |
| REND-07 | Phase 2 | Complete |
| REND-08 | Phase 3 | Complete |
| REND-09 | Phase 3 | Complete |
| CORD-01 | Phase 1 | Complete |
| CORD-02 | Phase 1 | Complete |
| CORD-03 | Phase 2 | Complete |
| STYL-01 | Phase 1 | Complete |
| STYL-02 | Phase 1 | Complete |
| STYL-03 | Phase 1 | Complete |
| STYL-04 | Phase 3 | Complete |
| STYL-05 | Phase 4 | Complete |
| NAVG-01 | Phase 4 | Complete |
| NAVG-02 | Phase 4 | Complete |
| NAVG-03 | Phase 4 | Complete |
| OUTP-01 | Phase 2 | Complete |
| OUTP-02 | Phase 2 | Complete |
| OUTP-03 | Phase 3 | Complete |
| OUTP-04 | Phase 4 | Complete |
| OUTP-05 | Phase 4 | Complete |
| OUTP-06 | Phase 4 | Complete |
| DATA-01 | Phase 2 | Complete |
| DATA-02 | Phase 2 | Complete |
| DATA-03 | Phase 2 | Complete |

**Coverage:**
- v1 requirements: 36 total
- Mapped to phases: 36
- Unmapped: 0

---
*Requirements defined: 2026-02-04*
*Last updated: 2026-02-04 after roadmap creation*
