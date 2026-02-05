# Phase 4: Integration - Context

**Gathered:** 2026-02-05
**Status:** Ready for planning

<domain>
## Phase Boundary

Production-ready CLI with batch processing, navigation links between displays, and professional polish. Convert directories of AHC files with inter-display navigation preserved as HTML anchor links.

</domain>

<decisions>
## Implementation Decisions

### CLI Interface
- Flexible input: accept single file, multiple files, or directory
- Directory mode processes all .ahc files recursively
- Progress feedback: per-file logging with summary at end
- Standard flags: --output, --verbose, --quiet, --help

### Navigation Behavior
- OpenDisplayByName interactions convert to relative HTML links (same directory assumption)
- Missing navigation targets: render as disabled link with visual indication (cursor: not-allowed, muted color)
- Include missing targets in dependency manifest for visibility

### Output Organization
- Default: --output flag specifies output directory (required for batch, optional for single file)
- Single file without --output: output alongside source
- Flat output structure (all HTML files in one directory for simple linking)
- Naming: {original-name}.html (preserve original filename)

### Error Handling
- Continue on individual file failures
- Log errors per file, continue processing remaining files
- Summary at end: X succeeded, Y failed, list of failures
- Exit code: 0 if all succeed, 1 if any fail

### Database Integration
- Query database for ALL available gems/styles before rendering batch
- Pre-resolve shared dependencies to minimize redundant lookups
- Manifest includes complete resolution status for debugging

### Claude's Discretion
- Exact CLI library choice (argparse, click, typer)
- Progress bar vs text logging implementation
- Verbosity levels
- Color output for terminal

</decisions>

<specifics>
## Specific Ideas

- User wants comprehensive gem/style resolution from database during testing to render graphics completely rather than showing placeholders
- Output should be suitable for executive presentations (industrial theme from Phase 2)
- CLI should feel professional and give useful feedback

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 04-integration*
*Context gathered: 2026-02-05*
