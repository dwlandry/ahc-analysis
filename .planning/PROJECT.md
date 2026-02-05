# AHC-to-HTML5 Converter

## What This Is

An internal tool that converts Emerson DeltaV Live AHC graphics files into professional HTML5 representations. Takes AHC files (XML format) containing industrial process graphics — pipes, valves, tanks, motors, instrumentation — and renders them as modern web graphics suitable for corporate presentations and plant overview dashboards.

## Core Value

**Reliably convert AHC files to visually impressive HTML5 graphics that convey industrial process information without requiring DeltaV software.**

If the rendering is unreliable or looks unprofessional, the tool has no value. Everything else (live data, navigation, polish) builds on this foundation.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Parse AHC XML files and extract display structure (dimensions, elements, positioning)
- [ ] Render primitive shapes: Rectangle, RoundedRectangle, Line, Triangle, Freeform (paths)
- [ ] Render Text elements with appropriate fonts and colors
- [ ] Render Gem (component) instances by resolving definitions from database
- [ ] Convert EMU coordinates to pixel positions for web display
- [ ] Resolve `GL.Library.*` style references with sensible defaults
- [ ] Handle nested Group elements with children
- [ ] Support inter-display navigation (OpenDisplayByName → HTML links)
- [ ] Generate placeholder graphics for unresolved Gems with visual indicator
- [ ] Produce manifest of missing/unresolved dependencies
- [ ] Output clean, self-contained HTML5 files
- [ ] Professional industrial aesthetic suitable for executive presentations

### Out of Scope

- Live OPC data integration — deferred to future phase after POC validates rendering
- Real-time animations — static rendering first, animations later
- User authentication/access control — internal tool, not deployed
- Editing/authoring AHC files — read-only conversion
- Mobile optimization — desktop/presentation focus
- Pixel-perfect DeltaV matching — functionally equivalent with modern styling

## Context

**AHC File Format:**
- XML-based, well-structured
- Root elements: `<Display>`, `<GemClass>`, `<LayoutTemplate>`, etc.
- Units: EMUs (914400 EMUs = 1 inch, roughly 96 pixels at standard DPI)
- Elements: Rectangle, RoundedRectangle, Line, Triangle, Freeform, Text, DataLink, Image, Gem, Group, Button
- Positioning: Absolute X/Y coordinates
- Styling: Hex colors or `GL.Library.*` references
- Data binding: `DVSYS["path"]`, `DLSYS.CondRead(...)` expressions (placeholder for now)
- Navigation: `<Interaction Action="PrimaryClick" Definition="OpenDisplayByName">`

**Available Data:**
- SQLite database (`ahc_samples.db`) with 4847 compressed files (zstd-3)
- File types: Display (262), GemClass (1035), SharedValue (2628), ControlDisplay (476), Layout (27)
- Sufficient coverage to resolve most Gem dependencies
- Sample loose AHC files for initial development

**Target Audience:**
- Corporate executives and investment teams
- Plant overview and high-level process visualization
- Needs to look professional and inspire confidence

## Constraints

- **Tech stack**: Python preferred — natural fit with existing SQLite data and XML parsing
- **Output format**: Static HTML5 + SVG + CSS (no server required for viewing)
- **Dependency**: zstandard library for database decompression
- **Quality bar**: Must look polished enough for executive presentations

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Python for implementation | SQLite integration, XML parsing, existing data format | — Pending |
| SVG for vector graphics | Freeform paths map naturally, scalable, CSS-styleable | — Pending |
| Dark industrial theme | Control room aesthetic, matches DeltaV conventions | — Pending |
| Database for Gem resolution | 1035 GemClass files available, enables dependency lookup | — Pending |

---
*Last updated: 2026-02-04 after initialization*
