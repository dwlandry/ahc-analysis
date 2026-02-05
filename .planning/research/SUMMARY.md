# Project Research Summary

**Project:** AHC-to-HTML5 Industrial Graphics Converter
**Domain:** Industrial HMI/SCADA Graphics Format Conversion
**Researched:** 2026-02-04
**Confidence:** MEDIUM-HIGH

## Executive Summary

This project is an XML-to-SVG/HTML5 graphics converter for DeltaV Live AHC files, designed to produce static visual representations of industrial process graphics for executive/investment viewing. The recommended approach follows a multi-stage transformation pipeline architecture (parsing -> resolution -> rendering) using Python 3.12/3.13 with proven libraries: lxml for high-performance XML parsing, drawsvg for SVG generation, and sqlite3 for component database access.

The core technical challenge is recursive Gem resolution with graceful degradation. AHC files contain nested component references (Gems) stored compressed in a SQLite database with 4847 entries. These must be resolved, decompressed (zstd), and rendered while handling missing definitions, circular dependencies, and deeply nested hierarchies. The architecture separates parsing from resolution from rendering, making each stage independently testable and allowing placeholder graphics for unresolved components.

Critical risks center on coordinate precision (EMU-to-pixel conversion accumulates errors), color format confusion (ARGB vs RGBA), and recursive resolution failures (stack overflow on deep nesting or cycles). These are mitigated through: single coordinate transformation service with consistent rounding, explicit color conversion functions tested early, and iterative resolution with depth limits and cycle detection. The MVP focuses on visual fidelity and missing component reporting rather than feature completeness, deferring live data integration, animation, and custom scripting to future versions.

## Key Findings

### Recommended Stack

The stack prioritizes stability, performance at scale (4847 files), and maintainability. Python 3.12 offers the best ecosystem compatibility; 3.13 is acceptable. All dependencies are production-ready with active maintenance verified as of January 2026.

**Core technologies:**
- **lxml 6.0.2**: XML parsing — 10-25x faster than stdlib ElementTree, provides parent/sibling navigation and full XPath support essential for resolving component references
- **drawsvg 2.4.1**: SVG generation — actively maintained (Jan 2026), clean API for shapes/paths/text, replaces unmaintained svgwrite
- **Jinja2 3.1.6**: HTML templating — industry standard for separating presentation from logic, template inheritance for consistent output
- **zstandard 0.25.0**: Decompression — mature bindings with streaming support for compressed Gem definitions in database
- **sqlite3 (stdlib)**: Database access — sufficient for read-only queries against 4847-file database with WAL mode for concurrent reads
- **Typer 0.21.1 + Rich 14.3.2**: CLI framework — type-hint driven arguments, built-in progress bars and tables for batch operations

**Notable decisions:**
- drawsvg over svgwrite (unmaintained since July 2022)
- lxml over ElementTree (parent navigation, XPath, performance)
- stdlib dataclasses over Pydantic for internal models (zero dependencies, sufficient type safety)
- zstandard library over Python 3.14 stdlib zstd (Python 3.14 adoption too early, fewer features)

### Expected Features

Visual fidelity is the primary table stake — executives will compare side-by-side with DeltaV Live, and any deviation undermines trust. This requires accurate shape rendering, text positioning, color matching, and preserved layering/grouping.

**Must have (table stakes):**
- Visual Fidelity — 95%+ accuracy on side-by-side comparison, shapes/text/colors match source
- Missing Component Reporting — clear actionable report of what couldn't be converted (no silent failures)
- Placeholder Graphics — visual indicators (red box with "?") where components missing
- Batch Processing — convert multiple files in one run without manual intervention
- Clean HTML5/SVG Output — valid markup that renders correctly across modern browsers

**Should have (competitive differentiators):**
- Inter-Display Navigation — clickable links preserving plant hierarchy (overview -> area -> unit -> equipment), highest-value feature for executive browsing
- Single HTML File Output — all assets embedded, no external dependencies or broken image issues
- Conversion Report — detailed JSON/HTML summary with success/warning/error statistics
- Command-Line Interface — scriptable for automation, CI/CD integration
- SVG Output — resolution-independent vector graphics (crisp at any zoom vs Canvas pixelation)

**Defer (v2+):**
- CSS Theming — corporate branding, dark/light modes (nice but not essential for initial value)
- Component Library Extensibility — custom component definitions (wait to see what's needed)
- Responsive Scaling — browser-native zoom sufficient initially
- Configuration File — command-line args sufficient for v1

**Explicitly out of scope (anti-features):**
- Live data integration — massive scope increase requiring OPC servers, authentication, real-time updates (DeltaV Live already does this)
- Animation support — ISA-101 discourages animation as operator distraction
- Interactive controls — buttons/sliders add complexity for static view
- Multi-format input — supporting iFix, WinCC fragments focus in v1
- Pixel-perfect reproduction — chasing 100% fidelity leads to endless edge cases, target 95%+

### Architecture Approach

The recommended architecture is a multi-stage transformation pipeline following compiler design patterns: parsing -> dependency resolution -> style resolution -> rendering -> output generation. This separates concerns cleanly, makes each stage independently testable, and allows easy extension for new element types or output formats.

**Major components:**
1. **AHC Parser** — parse XML files into internal AST using lxml, walk ContainedElements recursively, preserve parent-child relationships
2. **Element Registry + Visitor Pattern** — map element type names to handler classes, dispatch rendering operations without giant if/elif chains
3. **Gem Resolver** — resolve component references from SQLite database with lazy loading, LRU caching (1024 entries), cycle detection, depth limits (20 levels max)
4. **Style Resolver** — convert GL.Library.* references to concrete values (colors, fonts, line thickness) from database with documented defaults
5. **Coordinate Transformer** — centralize EMU-to-pixel conversion with consistent rounding strategy, handle nested transformations without precision loss
6. **SVG Renderers** — convert AST nodes to SVG elements via dispatched handlers (Rectangle, Ellipse, Text, Freeform, etc.)
7. **Navigation Processor** — extract OpenDisplayByName links, generate href mappings, validate against display inventory
8. **Output Generator** — assemble final HTML5 document with embedded SVG, CSS, optional JavaScript for navigation
9. **Manifest Generator** — track unresolved dependencies, missing Gems, generate actionable report

**Key patterns:**
- Element Registry with Visitor Pattern for AST traversal and rendering dispatch
- Lazy Resolution with LRU caching for Gem definitions (avoid loading all 4847 upfront)
- Coordinate Transformer as service for consistent unit conversion across all renderers
- Graceful degradation with placeholders when components can't be resolved

### Critical Pitfalls

1. **EMU-to-Pixel Conversion Precision Loss** — naive division introduces floating-point errors that accumulate across complex drawings, causing 1-2 pixel misalignments. Prevention: use consistent rounding strategy (round-half-even), preserve precision until final rendering, apply conversions at leaf level not intermediate containers. Test with alignment-critical displays (pipe networks).

2. **ARGB vs RGBA Color Format Confusion** — AHC uses #AARRGGBB (alpha first), CSS/SVG expects #RRGGBBAA or rgba(r,g,b,a). Direct use produces completely wrong colors. Prevention: create explicit color conversion function used everywhere, test with known values early. Phase 1 foundation.

3. **Recursive Gem Resolution Stack Overflow** — Gems containing Gems can exhaust call stack on deep nesting or circular references. Prevention: explicit depth limit (20 levels), track visited Gem IDs for cycle detection, use iterative resolution with explicit stack instead of recursion, generate placeholders for cycles. Phase 3 critical.

4. **SVG Namespace Omission** — programmatically generated SVG without `xmlns="http://www.w3.org/2000/svg"` renders as empty boxes. Prevention: always include namespace on root <svg> element, validate output against schema. Phase 2 foundation.

5. **Font Reference Resolution Failure** — GL.Library.S_InfoTextFont references must resolve to CSS font stacks or text renders in browser defaults (Times New Roman), destroying industrial aesthetic. Prevention: build font mapping table early (DeltaV font -> web-safe stack), use monospace for data (Consolas, Monaco), sans-serif for labels (Roboto, Segoe UI), log unresolved with fallback. Phase 2.

**Moderate risks:** SVG path parsing edge cases (Freeform elements), memory exhaustion on large XML files (use iterparse with clearing), cross-browser rendering inconsistencies (test in Chrome/Firefox/Safari/Edge), coordinate system origin mismatch (document AHC origin early), missing Gem placeholder strategy (visible box with name).

## Implications for Roadmap

Based on combined research, suggest **4 phases** following dependency order and risk mitigation:

### Phase 1: Foundation (Parser + Coordinate System)
**Rationale:** Establish core data flow and unit conversion before building on top. EMU-to-pixel and ARGB-to-RGBA conversion are critical path items that affect everything downstream.

**Delivers:**
- AHC XML parser (lxml) creating internal AST for Display/GemClass/ContextualDisplay
- Coordinate transformer with consistent EMU-to-pixel conversion
- Color conversion utilities (ARGB -> CSS rgba)
- Basic AST node definitions (dataclasses for shapes, groups, text)
- Database access layer for SQLite queries with WAL mode
- Element registry infrastructure

**Addresses from FEATURES.md:**
- Core parsing foundation for all features
- Database access for Gem resolution

**Avoids from PITFALLS.md:**
- Pitfall 1: EMU-to-pixel precision loss (addressed with transformer service)
- Pitfall 4: ARGB/RGBA color confusion (conversion function with tests)
- Pitfall 9: Coordinate origin mismatch (documented early)
- Pitfall 14: Zstd decompression errors (wrapped in try/except)

**Research flag:** Standard patterns, skip deep research. XML parsing and coordinate conversion are well-documented.

---

### Phase 2: Basic Rendering (Shapes + Text + SVG Output)
**Rationale:** Prove the pipeline works end-to-end with simplest elements before tackling complex Gem resolution. Delivers visible progress and validates architecture decisions.

**Delivers:**
- SVG renderers for basic shapes (Rectangle, Ellipse, Line, Polygon)
- Text renderer with font fallback mapping
- Freeform/Path renderer for complex shapes
- HTML5 output generator with Jinja2 templates
- Single-file output (embedded SVG, CSS)
- Style resolver with documented defaults

**Addresses from FEATURES.md:**
- Shape Rendering (table stakes)
- Text Rendering (table stakes)
- Color Accuracy (table stakes)
- Clean HTML5/SVG Output (table stakes)
- Single HTML File Output (differentiator)

**Avoids from PITFALLS.md:**
- Pitfall 2: SVG namespace omission (always include xmlns)
- Pitfall 5: Font reference failure (mapping table with fallbacks)
- Pitfall 6: SVG path edge cases (use established parsing library)
- Pitfall 11: Inconsistent style resolution (centralized function)
- Pitfall 12: Text baseline alignment (SVG dominant-baseline)

**Research flag:** Standard patterns for SVG generation. Minor research may be needed for DeltaV-specific font mappings (scan sample files for GL.Library.S_* font references).

---

### Phase 3: Component Resolution (Gems + Dependencies)
**Rationale:** Most complex technical challenge. Requires database access, decompression, recursive parsing, cycle detection, and graceful degradation. Built on validated foundation and rendering pipeline.

**Delivers:**
- Gem resolver with lazy loading and LRU caching
- Recursive resolution with depth limits and cycle detection
- Placeholder renderer for missing/unresolvable components
- Dependency manifest generator (JSON report)
- Style resolver database lookup (GL.Library.* references)

**Addresses from FEATURES.md:**
- Missing Component Reporting (table stakes)
- Placeholder Graphics (table stakes)
- Grouping/Layering preservation (table stakes via resolved Gems)
- Conversion Report foundation (differentiator)

**Avoids from PITFALLS.md:**
- Pitfall 3: Recursive resolution stack overflow (depth limit, cycle detection, iterative approach)
- Pitfall 7: Memory exhaustion (lazy loading, bounded LRU cache)
- Pitfall 10: Missing Gem strategy (placeholder with Gem name, manifest)

**Research flag:** NEEDS DEEPER RESEARCH during planning. Gem resolution logic depends on actual AHC file structure in database. Plan to scan sample files to understand:
- Gem reference patterns (how Definition paths are structured)
- Nesting depth distribution (how many levels are typical vs edge case)
- Common missing components (build prioritized mapping list)
- GL.Library.* reference patterns (what styles are actually used)

---

### Phase 4: Integration (Batch + Navigation + Polish)
**Rationale:** With core pipeline working, add usability features and cross-browser validation. Batch processing and navigation are high-value differentiators.

**Delivers:**
- Batch processing with progress feedback (Typer + Rich)
- Inter-display navigation link extraction and generation
- Link validation against display inventory
- Conversion report (JSON + HTML summary)
- Cross-browser testing and fixes
- CLI with configuration options

**Addresses from FEATURES.md:**
- Batch Processing (table stakes)
- Inter-Display Navigation (TOP DIFFERENTIATOR for executive use case)
- Progress Feedback (differentiator)
- Conversion Report (differentiator)
- Command-Line Interface (differentiator)
- Consistent Output (table stakes via deterministic processing)

**Avoids from PITFALLS.md:**
- Pitfall 8: Cross-browser rendering inconsistencies (test Chrome/Firefox/Safari/Edge)
- Pitfall 13: Output file naming collisions (unique names, folder structure)
- Pitfall 15: Navigation broken links (link validation, relative paths)

**Research flag:** Standard patterns for CLI and batch processing. Minor validation needed for OpenDisplayByName link format (scan sample files).

---

### Phase Ordering Rationale

**Dependency-driven:**
- Phase 1 before all others: coordinate/color conversion affects every renderer
- Phase 2 before Phase 3: need working SVG output before adding complex resolution
- Phase 3 before Phase 4: navigation links depend on resolved display content

**Risk-driven:**
- Address critical pitfalls early (EMU conversion, color format, SVG namespace in Phases 1-2)
- Defer complex Gem resolution until foundation proven (Phase 3)
- Cross-browser issues are polish, handle last (Phase 4)

**Value-driven:**
- Phase 2 delivers visible end-to-end progress (single display renders)
- Phase 3 unlocks realistic graphics (component resolution)
- Phase 4 adds usability (batch, navigation) on proven foundation

**Architecture-aligned:**
- Phases map to pipeline stages: Parse (1) -> Render (2) -> Resolve (3) -> Integrate (4)
- Each phase independently testable
- Can skip Phase 4 features if time-constrained, Phase 3 delivers core value

### Research Flags

**Phases needing deeper research during planning:**
- **Phase 3 (Gem Resolution):** Complex domain-specific logic. Need to analyze actual AHC file structure, Gem reference patterns, nesting depth distribution, GL.Library.* usage. Plan 1-2 hour research spike scanning database samples.

**Phases with standard patterns (skip research-phase):**
- **Phase 1 (Foundation):** XML parsing, unit conversion, database access are well-documented
- **Phase 2 (Rendering):** SVG generation patterns established, font fallbacks standard web dev
- **Phase 4 (Integration):** CLI frameworks and batch processing are solved problems

**Optional validation research:**
- Font mapping: Scan sample files for GL.Library.S_* font references to build comprehensive mapping table
- Navigation format: Verify OpenDisplayByName syntax and link structure from samples
- Common missing components: Analyze database to identify frequently referenced but missing Gems (prioritize mapping)

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | All libraries verified with current versions (Jan 2026), mature and actively maintained. lxml, drawsvg, Jinja2, zstandard all production-ready. |
| Features | MEDIUM-HIGH | Table stakes well-defined from ISA-101 standards and HMI best practices. Differentiators validated against commercial tools (DeltaV Live, Ignition Perspective). Anti-features clearly justified. Some uncertainty on component extensibility needs. |
| Architecture | HIGH | Multi-stage pipeline is proven compiler pattern. Element Registry + Visitor pattern well-documented for AST traversal. Coordinate transformer and lazy resolution are standard approaches. |
| Pitfalls | MEDIUM | Critical pitfalls (EMU conversion, color format, recursion, SVG namespace) verified from multiple sources. Font and cross-browser issues documented in official MDN/Chrome docs. Some industrial-specific items inferred from domain knowledge. |

**Overall confidence:** MEDIUM-HIGH

Stack and architecture are HIGH confidence (verified sources, production libraries, proven patterns). Features and pitfalls are MEDIUM-HIGH (industry standards + web research, some inference about DeltaV-specific behavior).

### Gaps to Address

**During Phase 1 planning:**
- Document AHC coordinate system origin (top-left vs bottom-left) by examining sample files
- Verify EMU values in sample data match expected 914,400 per inch ratio
- Test zstd decompression on actual database BLOBs to confirm format

**During Phase 3 planning (CRITICAL):**
- Analyze Gem reference patterns in database (Definition path structure, nesting depth)
- Identify most common GL.Library.* references to prioritize mapping
- Determine typical vs maximum Gem nesting depth to set reasonable depth limit
- Scan for circular references in existing database (may not exist but need to verify)

**During Phase 4 planning:**
- Verify OpenDisplayByName link syntax from sample files
- Test navigation across converted displays to confirm relative path handling
- Validate unique file naming strategy doesn't break on edge cases (special characters, long paths)

**Post-MVP validation:**
- Side-by-side visual comparison of 10-20 representative displays to measure fidelity percentage
- Executive user feedback on navigation usability
- Performance benchmarking on full 4847-file batch conversion

## Sources

### Primary (HIGH confidence)
- **STACK.md sources:** PyPI verified versions (lxml 6.0.2, drawsvg 2.4.1, Jinja2 3.1.6, zstandard 0.25.0, Typer 0.21.1, Rich 14.3.2), official Python docs (sqlite3, dataclasses, pathlib), lxml performance benchmarks
- **ARCHITECTURE.md sources:** Python AST module (Visitor pattern), lxml tutorial and performance docs, compiler design principles (parsing -> semantic analysis -> code generation)
- **PITFALLS.md sources:** MDN SVG documentation, openpyxl units documentation, Chrome developer blog font fallbacks, CSS-Tricks SVG gotchas

### Secondary (MEDIUM confidence)
- **FEATURES.md sources:** ISA-101 High Performance HMI standards (Adroit Technologies, ISA.org), DeltaV Live product data sheet (Emerson Feb 2025), HMI design best practices (Dataparc, Inductive Automation), SVG vs Canvas comparisons (JointJS, SitePoint)
- **PITFALLS.md sources:** EMU conversion article (startbigthinksmall.wordpress.com), SVG browser inconsistencies (Una Kravets), Python ElementTree memory issues (bugs.python.org)

### Tertiary (LOW confidence, needs validation)
- Font mapping recommendations (inferred from web-safe font standards, not DeltaV-specific)
- Gem nesting depth limits (estimated 20 levels, needs validation from actual database)
- Missing component frequency (unknown without database analysis)
- Navigation link format (OpenDisplayByName syntax assumed, needs verification)

---
*Research completed: 2026-02-04*
*Ready for roadmap: yes*
