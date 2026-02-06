# Phase 7: Verification & Polish - Context

**Gathered:** 2026-02-06
**Status:** Ready for planning

<domain>
## Phase Boundary

Verify Manifold_1000 renders correctly compared to Manifold_1000.png, fix remaining directory resolver issues discovered during verification, and close gaps before v1.1 sign-off. This phase does NOT add new element types or capabilities — it fixes what was built in Phases 5-6 and confirms it works end-to-end.

</domain>

<decisions>
## Implementation Decisions

### Gap Closure Strategy
- Debug and fix in priority order: background color resolution first (most visible issue), then gem resolution (most elements affected)
- Trace-first approach: add diagnostic logging/tracing to understand why resolver isn't working in render path before attempting fixes
- Background color: trace GL.Library.BackgroundColors.Blue-Gray resolution through the full render pipeline
- Gem resolution: trace a specific gem like Jefferson_Library.Navigation_Arrow to verify file indexing and naming convention translation
- Fix root causes, not symptoms — if the resolver isn't being invoked, wire it up properly rather than hardcoding values

### Test Adequacy
- Automated tests must catch the exact failures that visual inspection found:
  - Assert background color is NOT the dark default (#1a1a2e) — test the actual CSS/style value
  - Assert zero "[Gem: ... - not found]" placeholder strings in rendered output
  - Assert specific gem names (Jefferson_Library.Navigation_Arrow, etc.) do NOT appear as placeholder text
- No screenshot/pixel comparison — too brittle and complex for this project scope
- Tests should fail when resolution fails, not pass on partial matches

### Acceptance Threshold
- Structural match, not pixel-perfect: layout, element placement, and colors should match the PNG at a glance
- Intentional differences table (fonts, anti-aliasing, gradients, subpixel rendering) is acceptable as documented
- Key visual criteria from checklist: title visible, well columns on left, manifold grid in center, control panels on right
- Background must be light blue-gray (#E0E2EB), not dark theme
- Pipes must be steel blue (#6B8DAF)
- Equipment symbols (valves, flanges, navigation arrows) must render as graphics, not placeholder text

### Verification Workflow
- Automated tests run first to catch regressions
- Re-render Manifold_1000.html to output/verification/ after fixes
- Side-by-side browser comparison for final human sign-off
- Use the existing VERIFICATION_CHECKLIST.md format

### Claude's Discretion
- Exact debugging approach and diagnostic tooling
- Order of individual gem resolution fixes after initial trace
- Test organization (new test file vs extending existing)
- Whether to fix edge cases (circular self-references) or document as known limitations
- Logging/tracing implementation details

</decisions>

<specifics>
## Specific Ideas

- The 07-01-SUMMARY.md documents three root cause hypotheses to investigate:
  1. Render path not using directory resolver for all element types
  2. Gem naming mismatch (dots vs underscores in filename mapping)
  3. Background color lazy resolution not triggering during render
- Existing verification infrastructure (test suite + checklist) should be reused and strengthened, not rebuilt

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 07-verification---polish*
*Context gathered: 2026-02-06*
