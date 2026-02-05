# Phase 1: Foundation - Context

**Gathered:** 2026-02-04
**Status:** Ready for planning

<domain>
## Phase Boundary

Establish core infrastructure for parsing AHC files and converting coordinates/colors. Parse all four file types (Display, GemClass, SharedValue, ControlDisplay) into a structured data model. Convert EMU coordinates to pixels and ARGB hex colors to web RGBA format. This phase produces the foundation that rendering (Phase 2) builds upon.

</domain>

<decisions>
## Implementation Decisions

### Data Model Structure
- Tree structure mirroring XML hierarchy (Groups/Gems contain children)
- Common base interface for all elements: Name, X, Y, Width, Height, type discriminator
- Type-specific interfaces extend base (Line adds X1/Y1/X2/Y2, Text adds Font/Alignment, etc.)
- Properties that are References (e.g., `<Reference>GL.Library.S_VesselColor</Reference>`) stay as string references - resolution happens in Phase 3
- Preserve element order within ContainedElements/Children for z-order

### Error Handling
- Lenient parsing: unknown elements captured as "unknown" type with raw XML preserved
- Collect warnings in a structured array (file, line, message) - don't throw on unknowns
- Schema version extracted and stored; warn if different from expected (14.3.x tested)
- Malformed XML fails hard (parser error) - that's unrecoverable
- Missing required properties (like Name) generate warning, use placeholder

### File Type Handling
- Single unified parser handles all file types
- Root element determines file type: Display, GemClass, StandardValue, ContextualDisplay, LayoutTemplate
- Same element types (Rectangle, Text, Line, etc.) appear across all file types - reuse parsing logic
- File type stored in parsed output for downstream context

### Coordinate System
- Store all coordinates as integers in EMU internally (preserve precision)
- Provide conversion function: EMU to pixels at 96 DPI (divide by 9525, round to nearest)
- Handle both absolute positioning (X, Y) and line endpoints (X1, Y1, X2, Y2)
- SegmentPoints parsed as coordinate pairs

### Color Conversion
- Parse ARGB hex format: #AARRGGBB (8 characters after #)
- Convert to object: { a: number, r: number, g: number, b: number } (0-255 each)
- Provide conversion to CSS rgba(): `rgba(r, g, b, a/255)`
- References like `GL.Library.S_VesselColor` remain as strings until Phase 3

### Claude's Discretion
- Internal code organization (modules, file structure)
- Specific TypeScript types/interfaces naming conventions
- Test file organization
- Choice of XML parsing library

</decisions>

<specifics>
## Specific Ideas

- EMU conversion factor: 914,400 EMU per inch, so at 96 DPI: 9,525 EMU per pixel
- ARGB order (not RGBA) - alpha is FIRST in the hex string, opposite of CSS
- Property values can be either `<Value>...</Value>` or `<Reference>...</Reference>` - handle both patterns
- Some properties have nested wrappers: `<Value><SolidColorBrush><Color>...</Color></SolidColorBrush></Value>`
- Font definitions can be inline (`<Font><FontFamily>Arial</FontFamily>...`) or references (`<Reference>GL.Library.S_StrongTextFont</Reference>`)

</specifics>

<deferred>
## Deferred Ideas

None - discussion stayed within phase scope

</deferred>

---

*Phase: 01-foundation*
*Context gathered: 2026-02-04*
