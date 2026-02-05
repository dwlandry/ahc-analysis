---
phase: 06-directory-based-resolution
plan: 01
subsystem: resolution
tags: [resolver, directory, filesystem, gem, style]
dependency-graph:
  requires: [05-new-element-types]
  provides: [DirectoryResolver, DirectoryGemResolver, DirectoryStyleResolver]
  affects: [06-02]
tech-stack:
  added: []
  patterns: [lazy-loading, filename-index, case-insensitive-lookup]
key-files:
  created:
    - src/ahc_parser/resolver/directory_resolver.py
    - tests/test_directory_resolver.py
  modified:
    - src/ahc_parser/resolver/__init__.py
decisions:
  - decision: "Lazy index building"
    rationale: "Index 589 gems + 1247 styles only on first access to avoid startup cost"
    alternatives: ["Eager indexing", "On-demand per-lookup scanning"]
  - decision: "Case-insensitive lookup via lowercase keys"
    rationale: "Windows filesystem is case-insensitive but Python dicts are case-sensitive"
    alternatives: ["Case-preserving with casefold comparison"]
  - decision: "Filename mapping replaces first . with _"
    rationale: "AHC export convention: Jefferson_Library.Valve_ -> Jefferson_Library_Valve_.gc.ahc"
    alternatives: ["Full path parsing", "Regex matching"]
metrics:
  duration: "4 minutes"
  completed: "2026-02-05"
---

# Phase 06 Plan 01: Directory-Based Resolution Summary

Directory-based resolver infrastructure for resolving Gem definitions and StandardValue styles from loose .ahc files without requiring database import.

## One-Liner

DirectoryResolver with lazy filename index enabling Gem and style resolution from 589 .gc.ahc and 1247 .sv.ahc files in Jefferson export.

## What Was Built

### DirectoryResolver (Core Index Builder)
- Scans directory for `*.gc.ahc` (gem) and `*.sv.ahc` (style) files
- Builds case-insensitive index mapping filename stems to paths
- Lazy initialization: index builds on first `get_gem_path()` or `get_style_path()` call
- Filename mapping functions convert definition/reference strings to expected filenames

### DirectoryGemResolver
- Same interface as existing `GemResolver` (database-backed)
- Uses `DirectoryResolver` for path lookups instead of database queries
- Reads `.gc.ahc` files via `Path.read_text()` instead of `db.decompress()`
- Full cycle detection via `ResolutionContext`
- Session caching via `SessionCache`
- Returns `ResolvedGem` with parsed elements, width, and height

### DirectoryStyleResolver
- Same interface as existing `StyleResolver` (database-backed)
- Uses `DirectoryResolver` for path lookups
- Extracts `ColorValue`, `int`, or `str` from `.sv.ahc` files
- Supports default `Value/Value` path and `ThemeValues` fallback
- Session caching for resolved values

## Key Implementation Details

### Filename Mapping Logic

| Definition/Reference | Filename | Rule |
|---------------------|----------|------|
| `Jefferson_Library.Valve_NoControl_` | `Jefferson_Library_Valve_NoControl_.gc.ahc` | Replace first `.` with `_` |
| `Library.CD_Pipe` | `Library_CD_Pipe.gc.ahc` | Replace first `.` with `_` |
| `GL.Library.S_PipeColor` | `Library_S_PipeColor.sv.ahc` | Strip `GL.`, replace first `.` |

### Case Handling
- Index keys stored as lowercase
- Lookups normalize to lowercase before dictionary access
- Works cross-platform (Windows case-insensitive, Linux case-sensitive)

## Test Coverage

27 tests covering:
- Filename mapping functions (7 tests)
- DirectoryResolver index building (7 tests)
- DirectoryGemResolver resolution (4 tests)
- DirectoryStyleResolver resolution (6 tests)
- Jefferson export integration (3 tests)

## Files Changed

| File | Change | Lines |
|------|--------|-------|
| `src/ahc_parser/resolver/directory_resolver.py` | Created | 517 |
| `tests/test_directory_resolver.py` | Created | 407 |
| `src/ahc_parser/resolver/__init__.py` | Modified | +30 |

## Verification Results

```
# Index sizes
Gem count: 589
Style count: 1247

# Style resolution test
GL.Library.S_PipeColor -> ColorValue(a=255, r=107, g=141, b=175)

# Test results
27 tests passed in 0.68s
```

## Deviations from Plan

None - plan executed exactly as written.

## Decisions Made

1. **Lazy index building** - Build index only when first lookup occurs, avoiding startup cost for ~2400 file scan

2. **Case-insensitive via lowercase keys** - Normalize all index keys to lowercase to handle Windows/Linux filesystem differences

3. **Reuse existing cache/context** - Use `SessionCache` and `ResolutionContext` from existing resolvers rather than creating parallel infrastructure

## Risks and Mitigations

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Large directory scan time | Low | Lazy loading, only ~50ms for 2400 files |
| File encoding issues | Low | Explicit UTF-8 encoding in read_text() |
| Memory from caching all gems | Medium | Cache stores XML strings only, parsed on demand |

## Next Plan Readiness

Ready for 06-02 which will integrate DirectoryResolver into the rendering pipeline.

**Blockers:** None
**Concerns:** None

## Commits

| Hash | Type | Description |
|------|------|-------------|
| `41fff0c` | feat | Create DirectoryResolver with filename index |
| `c7119d3` | feat | Add DirectoryGemResolver class |
| `df7557d` | feat | Add DirectoryStyleResolver, exports, and tests |
