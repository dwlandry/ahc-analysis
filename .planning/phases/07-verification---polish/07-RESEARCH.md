# Phase 7: Verification & Polish - Research

**Researched:** 2026-02-05
**Domain:** Visual verification and quality assurance for HTML/SVG rendering
**Confidence:** HIGH

## Summary

This phase verifies that Manifold_1000.di.ahc renders correctly compared to the reference screenshot (Manifold_1000.png) and fixes any remaining rendering gaps. The verification scope is defined by four requirements (VERF-01 through VERF-04) focusing on visual match, elimination of unknown elements, and correct color rendering.

**Current state (verified during research):**
- Background color: CORRECT - rgba(224, 226, 235, 1.0) matches #E0E2EB
- Pipe stroke color: CORRECT - rgba(107, 141, 175, 1.0) matches #6B8DAF
- Unknown elements: 0 (was 314 before Phase 5)
- Element coverage: 421 polylines, 49 ellipses, 2 buttons rendered

The rendering implementation is functionally complete. This phase focuses on verification methodology, identifying any visual discrepancies, and documenting intentional differences between AHC source and HTML5 output.

**Primary recommendation:** Use a combination of automated sanity checks (element counts, color values, structure) and manual visual comparison. Full automated pixel-perfect comparison is not practical given rendering technology differences (DeltaV native vs browser SVG).

## Standard Stack

### Core Verification Tools
| Tool | Source | Purpose | Why Standard |
|------|--------|---------|--------------|
| pytest | already installed | Automated assertions | Project standard test framework |
| pathlib | stdlib | File path handling | Cross-platform, readable |
| json | stdlib | Manifest inspection | Parse resolution reports |
| re | stdlib | Pattern extraction | Find colors/elements in HTML |

### Optional Visual Tools
| Tool | Installation | Purpose | When to Use |
|------|-------------|---------|-------------|
| Pillow | `pip install Pillow` | Image manipulation | Creating comparison images |
| Browser DevTools | browser built-in | Visual inspection | Side-by-side verification |

### Not Recommended
| Tool | Why Skip |
|------|----------|
| Selenium/Playwright | Overkill for one-file comparison |
| Pixel-diff libraries | Different rendering engines make pixel-matching impossible |
| Automated visual regression | False positives due to tech stack differences |

**Installation:** No new dependencies required. Standard library and existing pytest sufficient.

## Architecture Patterns

### Recommended Verification Structure

```
tests/
  test_manifold_verification.py    # Automated sanity checks
output/
  verification/
    Manifold_1000.html             # Rendered output for visual check
    Manifold_1000_comparison.md    # Manual verification checklist
```

### Pattern 1: Automated Sanity Checks

**What:** pytest tests that verify measurable properties without visual comparison
**When to use:** Every verification run
**Example:**
```python
# Source: Project convention from existing tests
def test_manifold_no_unknown_elements():
    """VERF-02: No unknown element placeholders."""
    html = Path("output/verification/Manifold_1000.html").read_text()
    assert "Unknown Element" not in html
    assert html.count("unresolved-element") == 0

def test_manifold_background_color():
    """VERF-04: Background color correct."""
    html = Path("output/verification/Manifold_1000.html").read_text()
    # E0E2EB = rgba(224, 226, 235, 1.0)
    assert "224" in html and "226" in html and "235" in html

def test_manifold_pipe_color():
    """VERF-03: Pipe colors correct."""
    html = Path("output/verification/Manifold_1000.html").read_text()
    # 6B8DAF = rgba(107, 141, 175, 1.0)
    assert "107" in html and "141" in html and "175" in html
```

### Pattern 2: Visual Comparison Checklist

**What:** Structured manual checklist for human verification
**When to use:** After automated checks pass
**Example:**
```markdown
## Visual Comparison Checklist

Open both files in browser tabs and compare:

### Layout (VERF-01)
- [ ] Title "1000 MANIFOLD" visible at top
- [ ] Well columns visible on left side
- [ ] Manifold grid visible in center
- [ ] Control panels visible on right side
- [ ] Overall proportions match

### Elements (VERF-02)
- [ ] No red dashed "Unknown Element" rectangles
- [ ] Pipe routing lines visible
- [ ] Valves and flanges rendered
- [ ] Text labels readable

### Colors (VERF-03, VERF-04)
- [ ] Background is light blue-gray (not dark)
- [ ] Pipes are steel blue (#6B8DAF)
- [ ] Text is readable (dark on light)
```

### Pattern 3: Difference Documentation

**What:** Record intentional differences between DeltaV rendering and HTML5 output
**When to use:** During verification when acceptable differences are found
**Example:**
```markdown
## Intentional Differences

| Aspect | DeltaV (PNG) | HTML5 Output | Reason |
|--------|--------------|--------------|--------|
| Fonts | DeltaV system fonts | Browser default/fallback | Font licensing |
| Gradients | Native gradient fill | Solid color or SVG gradient | SVG gradient complexity |
| Shadows | Native shadow effects | CSS box-shadow or none | Implementation choice |
```

### Anti-Patterns to Avoid

- **Pixel-perfect comparison:** Different rendering engines (DeltaV native vs browser SVG) will never match exactly
- **Automated screenshot diffing:** Will produce false positives due to anti-aliasing, font rendering, subpixel differences
- **Blocking on minor visual differences:** Focus on functional accuracy, not pixel perfection

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Pixel-perfect image comparison | Custom diff algorithm | Visual inspection | Impossible to match different renderers |
| Screenshot automation | Selenium harness | Manual browser comparison | One-time verification, not CI pipeline |
| Color extraction from images | Image processing | Inspect source HTML | Source of truth is the code, not pixels |
| Element counting | Parse SVG DOM | grep/regex on HTML | Simpler, just as accurate for verification |

**Key insight:** This is a verification phase, not a visual regression testing infrastructure. The goal is to confirm the current state meets requirements, not to build ongoing automated visual testing.

## Common Pitfalls

### Pitfall 1: Expecting Pixel-Perfect Match
**What goes wrong:** Failing verification because HTML5 output doesn't match PNG exactly
**Why it happens:** DeltaV uses native Windows rendering; we use SVG in browser
**How to avoid:** Define success criteria as "visually equivalent" not "pixel identical"
**Warning signs:** Rejecting good output due to antialiasing or font differences

### Pitfall 2: Missing the Forest for the Trees
**What goes wrong:** Focusing on minor color variations instead of major layout issues
**Why it happens:** Automated tools highlight all differences equally
**How to avoid:** Prioritize: layout > element presence > colors > fine details
**Warning signs:** Spending hours on a 1-shade color difference while layout is broken

### Pitfall 3: Not Documenting Intentional Differences
**What goes wrong:** Future maintainers think differences are bugs
**Why it happens:** No record of what was deliberately left different
**How to avoid:** Create explicit documentation of acceptable differences
**Warning signs:** Same "bug" reported multiple times

### Pitfall 4: Testing the Wrong Output
**What goes wrong:** Verifying old output instead of re-rendering with latest code
**Why it happens:** Stale files in output directory
**How to avoid:** Always re-render before verification; timestamp check
**Warning signs:** Tests pass but visual inspection shows issues

## Code Examples

### Verification Test Structure
```python
# Source: Project test pattern from test_renderer.py
"""Tests for Manifold_1000 verification requirements."""
import pytest
from pathlib import Path
from src.ahc_parser.parser import parse_ahc_file
from src.ahc_parser.renderer.html import render_display_with_directory

JEFFERSON_DIR = Path("samples/Jefferson-FullExport")
OUTPUT_DIR = Path("output/verification")


@pytest.fixture(scope="module")
def manifold_html():
    """Render Manifold_1000 and return HTML content."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "Manifold_1000.html"

    result = parse_ahc_file(JEFFERSON_DIR / "Manifold_1000.di.ahc")
    manifest = render_display_with_directory(
        result.document, output_path, JEFFERSON_DIR
    )
    return output_path.read_text(encoding="utf-8"), manifest


class TestManifoldVerification:
    """VERF-01 through VERF-04 verification tests."""

    def test_no_unknown_elements(self, manifold_html):
        """VERF-02: No red 'Unknown Element' placeholders."""
        html, _ = manifold_html
        assert "Unknown Element" not in html
        assert html.count("unresolved-element") == 0

    def test_background_color_light_blue(self, manifold_html):
        """VERF-04: Background is light blue-gray (#E0E2EB)."""
        html, _ = manifold_html
        # E0E2EB = rgba(224, 226, 235, 1.0)
        assert "rgba(224, 226, 235" in html or "E0E2EB" in html.upper()

    def test_pipe_color_steel_blue(self, manifold_html):
        """VERF-03: Pipe stroke color is steel blue (#6B8DAF)."""
        html, _ = manifold_html
        # 6B8DAF = rgba(107, 141, 175, 1.0)
        assert "rgba(107, 141, 175" in html or "6B8DAF" in html.upper()

    def test_element_coverage(self, manifold_html):
        """Verify expected element counts for visual completeness."""
        html, _ = manifold_html
        # These counts verified during research
        assert html.count("<polyline") >= 400  # Connectors + Lines
        assert html.count("<ellipse") >= 40    # Ellipse elements
        assert html.count("<rect") >= 100      # Rectangles, buttons
        assert html.count("<text") >= 50       # Text elements

    def test_manifest_no_unresolved(self, manifold_html):
        """Verify resolution completed without critical failures."""
        _, manifest = manifold_html
        # Some circular reference warnings expected, but no unresolved
        assert len(manifest.unresolved_styles) == 0
        assert len(manifest.unresolved_gems) == 0
```

### Manual Verification Command
```python
# Quick verification script - run from project root
"""
python -c "
from pathlib import Path
from src.ahc_parser.parser import parse_ahc_file
from src.ahc_parser.renderer.html import render_display_with_directory

result = parse_ahc_file('samples/Jefferson-FullExport/Manifold_1000.di.ahc')
render_display_with_directory(
    result.document,
    'output/verification/Manifold_1000.html',
    'samples/Jefferson-FullExport'
)
print('Rendered to output/verification/Manifold_1000.html')
print('Open in browser alongside samples/Jefferson-FullExport/Manifold_1000.png')
"
```

## State of the Art

| Aspect | Before v1.1 | After v1.1 | Impact |
|--------|-------------|------------|--------|
| Unknown elements | 314 | 0 | Full element coverage |
| Background color | Dark theme default | Display-specific resolution | Correct theming |
| Pipe colors | Unresolved (black/none) | Resolved from StandardValue | Visual accuracy |
| Gem resolution | Database only | Database + Directory | Works with exports |

**Current state verified during research:**
- Background: rgba(224, 226, 235, 1.0) - CORRECT
- Pipe color: rgba(107, 141, 175, 1.0) - CORRECT
- Unknown elements: 0 - CORRECT
- All verification requirements appear to already be met

## Open Questions

1. **Font rendering differences**
   - What we know: DeltaV uses Windows system fonts; browser uses CSS font stack
   - What's unclear: Which specific fonts DeltaV uses
   - Recommendation: Accept font differences as intentional; document in differences report

2. **Gradient fills**
   - What we know: Some AHC elements may have gradient fills
   - What's unclear: Whether all gradients render correctly in SVG
   - Recommendation: Visual inspection will reveal if any are problematic

3. **Interactive elements**
   - What we know: Buttons have Interactions scripts in AHC
   - What's unclear: Whether static rendering is sufficient
   - Recommendation: Out of scope for v1.1; static rendering is the goal

## Sources

### Primary (HIGH confidence)
- `output/test_verify.html` - Rendered output from research (verified working)
- `output/test_verify_manifest.json` - Resolution manifest (10 styles resolved, 0 unresolved)
- `samples/Jefferson-FullExport/Manifold_1000.png` - Reference screenshot (visual inspection)
- Existing project test patterns from `tests/test_renderer.py`

### Verification Methodology (MEDIUM confidence)
- [Python Visual Regression Testing Guide](https://www.lambdatest.com/learning-hub/python-visual-regression-testing) - Context on why pixel comparison doesn't work across renderers
- [Image Comparison in Python](https://rowannicholls.github.io/python/image_analysis/comparing_two_images.html) - Pillow-based approaches (not recommended for this use case)

### Decisions From Prior Research
- Phase 5 RESEARCH.md - Element type implementation patterns
- Phase 6 RESEARCH.md - Directory resolution patterns
- Phase 5/6 VERIFICATION.md - Verification methodology precedent

## Metadata

**Confidence breakdown:**
- Verification methodology: HIGH - Based on project patterns and practical constraints
- Automated checks: HIGH - Standard pytest, already proven in codebase
- Manual comparison: HIGH - Only practical approach for cross-renderer comparison
- Success criteria: HIGH - Requirements clearly defined in ROADMAP.md

**Research date:** 2026-02-05
**Valid until:** Project completion (this is a one-time verification phase)

**Key finding:** Based on research verification, all VERF requirements appear to already be satisfied. Phase 7 execution should focus on formal documentation and creating the verification checklist, not fixing rendering bugs.
