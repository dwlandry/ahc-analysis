# AHC-to-HTML5 Converter

## What This Is

A Python tool that converts Emerson DeltaV Live AHC graphics files into professional HTML5 representations. Takes AHC files (XML format) containing industrial process graphics — pipes, valves, tanks, motors, instrumentation — and renders them as modern web graphics suitable for corporate presentations and plant overview dashboards.

## Core Value

**Reliably convert AHC files to visually impressive HTML5 graphics that convey industrial process information without requiring DeltaV software.**

If the rendering is unreliable or looks unprofessional, the tool has no value. Everything else (live data, navigation, polish) builds on this foundation.

## Requirements

### Validated

- Parse AHC XML files and extract display structure (dimensions, elements, positioning) — v1.0
- Render primitive shapes: Rectangle, RoundedRectangle, Line, Triangle, Freeform (paths) — v1.0
- Render Text elements with appropriate fonts and colors — v1.0
- Render Gem (component) instances by resolving definitions from database — v1.0
- Convert EMU coordinates to pixel positions for web display — v1.0
- Resolve `GL.Library.*` style references with sensible defaults — v1.0
- Handle nested Group elements with children — v1.0
- Support inter-display navigation (OpenDisplayByName to HTML links) — v1.0
- Generate placeholder graphics for unresolved Gems with visual indicator — v1.0
- Produce manifest of missing/unresolved dependencies — v1.0
- Output clean, self-contained HTML5 files — v1.0
- Professional industrial aesthetic suitable for executive presentations — v1.0

### Active

**v1.1 Rendering Accuracy** — Make Manifold_1000 render correctly

- Implement Connector element (pipe routing with segments)
- Implement EmbeddedGem element (inline component definitions)
- Implement Ellipse element
- Implement Button element
- Directory-based Gem/Style resolver (scan loose .ahc files)
- Use display's actual BackgroundColor (not forced dark theme)
- Resolve GL.Library.* style references from StandardValue files

### Out of Scope

- Live OPC data integration — deferred to future phase after POC validates rendering
- Real-time animations — static rendering first, animations later
- User authentication/access control — internal tool, not deployed
- Editing/authoring AHC files — read-only conversion
- Mobile optimization — desktop/presentation focus
- Pixel-perfect DeltaV matching — functionally equivalent with modern styling

## Context

**Current State (v1.0):**
- 4,484 LOC Python source + 1,613 LOC tests
- Tech stack: Python, lxml, zstandard, Click, Jinja2
- 38 Python files across src/ahc_parser and tests
- 109 tests (108 passing, 1 skipped)
- 1,143 HTML files successfully generated from Jefferson export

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

- **Tech stack**: Python — natural fit with existing SQLite data and XML parsing
- **Output format**: Static HTML5 + SVG + CSS (no server required for viewing)
- **Dependency**: zstandard library for database decompression
- **Quality bar**: Must look polished enough for executive presentations

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Python for implementation | SQLite integration, XML parsing, existing data format | Good |
| SVG for vector graphics | Freeform paths map naturally, scalable, CSS-styleable | Good |
| Dark industrial theme | Control room aesthetic, matches DeltaV conventions | Revisit — v1.1 uses display's own background |
| Database for Gem resolution | 1035 GemClass files available, enables dependency lookup | Good |
| Registry pattern for handlers | Clean dispatch, easy to add new element types | Good |
| EMU storage with output conversion | Preserves precision, avoids FP errors | Good |
| Click for CLI | Simple, well-documented, handles validation | Good |
| Jinja2 for HTML templates | Clean separation of HTML structure from Python | Good |
| zstd stream_reader | Handles headerless compressed content in database | Good |
| Immutable ResolutionContext | Clean stack unwinding without explicit pop() | Good |

| Directory-based resolver | Jefferson export has loose files, simpler than populating DB | — Pending |

---
*Last updated: 2026-02-05 after starting v1.1 milestone*
