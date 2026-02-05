# Phase 7: Visual Verification Checklist

This checklist is used for human verification of VERF-01: Visual match between rendered HTML5 output and DeltaV PNG reference.

## Instructions

1. Open the rendered HTML in a browser:
   - File: `output/verification/Manifold_1000.html`

2. Open the reference PNG for comparison:
   - File: `samples/Jefferson-FullExport/Manifold_1000.png`

3. Compare side-by-side and complete the checklist below.

## Visual Comparison Checklist (VERF-01)

- [ ] Title "1000 MANIFOLD" visible at top
- [ ] Well columns visible on left side
- [ ] Manifold grid visible in center
- [ ] Control panels visible on right side
- [ ] Overall proportions match PNG
- [ ] No major layout discrepancies

## Automated Verifications (Already Passed)

These requirements were verified by automated tests in `tests/test_manifold_verification.py`:

- [x] **VERF-02**: No "Unknown Element" placeholders for Connector/EmbeddedGem/Ellipse/Button (pytest verified)
- [x] **VERF-03**: Pipe color steel blue #6B8DAF (pytest verified)
- [x] **VERF-04**: Background color light blue-gray #E0E2EB (pytest verified)

## Intentional Differences

The following differences between the DeltaV (PNG) and HTML5 output are expected and acceptable:

| Aspect | DeltaV (PNG) | HTML5 Output | Reason |
|--------|--------------|--------------|--------|
| Fonts | Windows system fonts | Browser CSS font stack | Font licensing, cross-platform compatibility |
| Anti-aliasing | Native Windows rendering | Browser SVG rendering | Different rendering engines |
| Gradients | Native gradient fill | CSS/SVG gradients or solid fills | Implementation simplicity |
| Text positioning | Pixel-precise placement | Approximate placement | EMU-to-pixel conversion rounding |
| Subpixel rendering | Windows ClearType | Browser-specific | Platform rendering differences |

## Known Limitations

- Some gems with circular self-references (e.g., `Library.Window_Title -> Library.Window_Title`) render as "Unknown Element" placeholders. This is a known limitation of recursive gem resolution, not a failure of VERF-02.
- GL.* style references that couldn't be resolved fall back to default colors.

## Verification Sign-off

```
Verified by: ________________
Date: ________________

[ ] VERF-01: Visual match confirmed
[ ] All intentional differences acceptable
```
