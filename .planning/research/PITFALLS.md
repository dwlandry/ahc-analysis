# Domain Pitfalls: AHC-to-HTML5 Graphics Converter

**Domain:** Industrial graphics format conversion (XML to SVG/HTML5)
**Researched:** 2026-02-04
**Overall Confidence:** MEDIUM (based on web research, some industrial-specific items from domain knowledge)

---

## Critical Pitfalls

Mistakes that cause rewrites or major issues. Address these in early phases.

---

### Pitfall 1: EMU-to-Pixel Conversion Precision Loss

**What goes wrong:** EMU values (914400 per inch) are high-precision integers. Naive division to pixels introduces floating-point errors that accumulate across complex drawings, causing elements to misalign by 1-2 pixels. Over a large display with hundreds of elements, cumulative drift becomes visible.

**Why it happens:** Developers treat the conversion as simple division (`emu / 9525` for 96 DPI) without considering:
- Integer truncation vs. rounding
- Coordinate system origin differences
- Accumulation across nested transformations

**Consequences:**
- Elements don't line up at expected boundaries
- Pipes don't connect to equipment correctly
- Text overlaps adjacent elements
- Professional appearance destroyed

**Prevention:**
1. Use consistent rounding strategy throughout (round-half-even recommended)
2. Preserve precision until final rendering step
3. Apply conversions at the leaf level, not intermediate containers
4. Test with alignment-critical displays (pipe networks, panel layouts)

**Detection:**
- Visual inspection showing 1-2 pixel gaps between supposedly-connected elements
- Pipe endpoints not meeting equipment ports
- Text touching element borders when it shouldn't

**Phase:** Address in Phase 1 (parsing/coordinate foundation)

**Sources:** [EMU conversion formulas](https://startbigthinksmall.wordpress.com/2010/01/04/points-inches-and-emus-measuring-units-in-office-open-xml/), [openpyxl units documentation](https://openpyxl.readthedocs.io/en/stable/api/openpyxl.utils.units.html)

---

### Pitfall 2: SVG Namespace Omission in Dynamic Generation

**What goes wrong:** SVG elements created programmatically render as empty boxes or don't render at all in browsers.

**Why it happens:** SVG elements MUST be created in the SVG namespace (`http://www.w3.org/2000/svg`). When generating SVG through string concatenation or DOM manipulation, forgetting the namespace causes browsers to treat elements as unknown HTML tags.

**Consequences:**
- Entire graphics fail to render
- Works in some browsers, fails in others
- Debugging is frustrating because the SVG "looks correct" in source

**Prevention:**
1. When generating SVG as strings: Always include `xmlns="http://www.w3.org/2000/svg"` on root `<svg>` element
2. When using DOM APIs: Use `document.createElementNS('http://www.w3.org/2000/svg', tagName)`
3. Validate output SVG against schema before shipping

**Detection:**
- Elements appear in DOM inspector but not visually rendered
- Browser console may show warnings about unknown elements
- Works in one browser but not another

**Phase:** Address in Phase 2 (SVG generation foundation)

**Sources:** [CSS-Tricks: 6 Common SVG Fails](https://css-tricks.com/6-common-svg-fails-and-how-to-fix-them/), [SVG Browser Inconsistencies](https://una.im/weird-svg-issues)

---

### Pitfall 3: Recursive Gem Resolution Stack Overflow

**What goes wrong:** Gem components can contain other Gems, and resolving them naively with recursion can exhaust the call stack on deeply nested hierarchies.

**Why it happens:**
- No depth limit on resolution
- Circular references in Gem definitions (Gem A contains Gem B contains Gem A)
- Very deep legitimate nesting (5-10+ levels in complex equipment)

**Consequences:**
- Python `RecursionError` crashes the converter
- Malformed AHC files cause complete failure instead of graceful degradation
- Performance degrades exponentially with nesting depth

**Prevention:**
1. Implement explicit depth limit (recommend 20 levels max)
2. Track visited Gem IDs during resolution to detect cycles
3. Use iterative resolution with explicit stack instead of recursion
4. Generate placeholder for cycles with warning message

**Detection:**
- `RecursionError` or stack overflow during conversion
- Infinite loops during Gem resolution
- Conversion hangs on specific files

**Phase:** Address in Phase 3 (Gem resolution)

**Sources:** [CVE-2024-8176 Stack Overflow in XML Parsing](https://securityvulnerability.io/vulnerability/CVE-2024-8176), [Recursive XML Parsing patterns](https://joshuanatan.medium.com/recursive-xml-parsing-1e907c71935b)

---

### Pitfall 4: ARGB vs RGBA Color Format Confusion

**What goes wrong:** AHC files use `#AARRGGBB` format (alpha first), but CSS/SVG expect `#RRGGBBAA` (alpha last) or `rgba(r, g, b, a)` format. Direct use of AHC color values produces completely wrong colors.

**Why it happens:**
- Windows GDI+ and many Microsoft formats use ARGB
- Web standards use RGBA
- Both are 8-character hex strings, so no obvious error
- Alpha of FF (opaque) in ARGB position becomes red in RGBA interpretation

**Consequences:**
- Colors completely wrong (e.g., white becomes black, red becomes blue)
- Alpha transparency broken
- Graphics look nothing like source

**Prevention:**
1. Create explicit color conversion function used everywhere
2. Parse ARGB: `#AARRGGBB` -> extract AA, RR, GG, BB separately
3. Output as CSS: `rgba(RR, GG, BB, AA/255)` or `#RRGGBBAA`
4. Unit test color conversion with known values

```python
def argb_to_css(argb_hex: str) -> str:
    """Convert #AARRGGBB to CSS rgba()"""
    if argb_hex.startswith('#'):
        argb_hex = argb_hex[1:]
    a = int(argb_hex[0:2], 16)
    r = int(argb_hex[2:4], 16)
    g = int(argb_hex[4:6], 16)
    b = int(argb_hex[6:8], 16)
    return f"rgba({r}, {g}, {b}, {a/255:.3f})"
```

**Detection:**
- Colors obviously wrong when compared to DeltaV
- Transparent elements appearing opaque or vice versa
- Systematic color shifts (red/blue swapped)

**Phase:** Address in Phase 1 (color handling foundation)

**Sources:** [RGBA vs ARGB formats](https://www.myfixguide.com/color-converter/), [Hex color format differences](https://rgbacolorpicker.com/hex-to-rgba)

---

### Pitfall 5: Font Reference Resolution Failure

**What goes wrong:** AHC files reference fonts like `GL.Library.S_InfoTextFont` which resolve to font definitions elsewhere. If these aren't resolved, text renders in browser defaults, destroying the industrial aesthetic.

**Why it happens:**
- Font definitions may be in separate library files
- System fonts may not exist on target machine
- No mapping from DeltaV font names to web-safe equivalents

**Consequences:**
- Text renders in Times New Roman or Arial instead of industrial fonts
- Text sizing wrong (different fonts have different metrics)
- Layout breaks because text doesn't fit allocated space
- Unprofessional appearance

**Prevention:**
1. Build font mapping table early (DeltaV font name -> CSS font stack)
2. Use web-safe fallback fonts that approximate industrial look (e.g., `Consolas`, `Roboto Mono`, `monospace`)
3. Embed common fonts or use Google Fonts for industrial-looking alternatives
4. Log unresolved font references with fallback used

**Recommended font mapping:**
```css
/* Industrial monospace for data displays */
--font-data: 'Consolas', 'Monaco', 'Courier New', monospace;

/* Industrial sans-serif for labels */
--font-label: 'Roboto', 'Segoe UI', 'Arial', sans-serif;

/* Display/title fonts */
--font-display: 'Orbitron', 'Roboto Condensed', 'Impact', sans-serif;
```

**Detection:**
- Text obviously wrong font family
- Text overflowing containers
- Different text appearance across browsers
- Console warnings about missing fonts

**Phase:** Address in Phase 2 (text rendering) with mapping table

**Sources:** [Chrome font fallbacks](https://developer.chrome.com/blog/font-fallbacks), [CSS Font Fallbacks](https://www.w3schools.com/cssref/css_fonts_fallbacks.php)

---

## Moderate Pitfalls

Mistakes that cause delays or technical debt. Address after critical path is working.

---

### Pitfall 6: SVG Path Command Parsing Edge Cases

**What goes wrong:** Freeform elements generate SVG path `d` attributes. Edge cases in path syntax cause rendering failures.

**Why it happens:**
- Negative numbers without separating space: `M10-5` is valid but confusing
- Arc flags are single digits that can run together: `A10 10 0 00 20 30`
- Implicit lineto after moveto: `M0 0 10 10` means `M0 0 L10 10`
- Relative vs absolute commands (lowercase vs uppercase)

**Prevention:**
1. Use established SVG path parsing library (`svgpathtools` for Python)
2. Always output explicit separators (spaces or commas) between numbers
3. Test with complex freeform shapes from real AHC files
4. Validate generated paths render correctly in multiple browsers

**Detection:**
- Complex shapes render incorrectly or not at all
- Shapes appear in wrong position
- Curves have wrong curvature

**Phase:** Address in Phase 2 (Freeform rendering)

**Sources:** [MDN SVG Paths](https://developer.mozilla.org/en-US/docs/Web/SVG/Tutorials/SVG_from_scratch/Paths), [svg.path PyPI](https://pypi.org/project/svg.path/)

---

### Pitfall 7: Memory Exhaustion on Large XML Files

**What goes wrong:** Loading entire AHC files into memory with `ElementTree.parse()` works for small files but crashes on large displays with hundreds of elements.

**Why it happens:**
- `ElementTree` loads entire document into memory
- `iterparse()` still retains parsed elements unless explicitly cleared
- Large Gem libraries can be megabytes when decompressed

**Prevention:**
1. Use `iterparse()` with explicit `elem.clear()` after processing
2. Process Gems on-demand rather than loading entire database
3. Implement lazy loading for GemClass definitions
4. Test with largest files in database

```python
def iter_elements(filepath):
    """Memory-efficient XML iteration"""
    for event, elem in ET.iterparse(filepath, events=['end']):
        if elem.tag == 'Element':
            yield elem
            elem.clear()  # Release memory
```

**Detection:**
- `MemoryError` on large files
- Conversion slows dramatically with file size
- System becomes unresponsive during conversion

**Phase:** Address if performance issues arise (Phase 1 foundation)

**Sources:** [ElementTree memory issues](https://bugs.python.org/issue35502), [lxml memory best practices](https://webscraping.ai/faq/lxml/what-are-the-best-practices-for-managing-memory-usage-when-using-lxml)

---

### Pitfall 8: Cross-Browser SVG Rendering Inconsistencies

**What goes wrong:** SVG renders correctly in Chrome but appears broken in Firefox, Safari, or Edge.

**Why it happens:**
- Transform-origin handling differs between browsers
- SVG text rendering varies significantly
- Filter effects (blur, shadow) render differently
- ViewBox interpretation edge cases

**Specific issues:**
- Firefox: transform-origin on SVG elements didn't work like Chrome until Firefox 42+
- Safari: Text rendering with custom fonts has many quirks
- Edge: Legacy Edge had different SVG filter implementations

**Prevention:**
1. Test in Chrome, Firefox, Safari, Edge during development
2. Avoid complex SVG filters; prefer CSS shadows/effects
3. Use explicit viewBox on all SVG elements
4. Prefer CSS transforms over SVG transform attributes for animations

**Detection:**
- Graphics look different across browsers
- Elements positioned differently
- Filters/effects missing or wrong

**Phase:** Address in Phase 4 (cross-browser validation)

**Sources:** [3 Weird SVG Browser Inconsistencies](https://una.im/weird-svg-issues), [5 Gotchas for SVG in Production](https://css-tricks.com/gotchas-on-getting-svg-into-production/)

---

### Pitfall 9: Coordinate System Origin Mismatch

**What goes wrong:** Elements appear inverted or positioned incorrectly because AHC and SVG have different coordinate origins.

**Why it happens:**
- Some graphics systems use bottom-left origin (Cartesian)
- SVG uses top-left origin (screen coordinates)
- Y-axis may need inversion
- Transformation matrices may need adjustment

**Prevention:**
1. Verify AHC coordinate system early (document it!)
2. If needed, apply Y-axis flip at container level: `transform: scaleY(-1)`
3. Keep coordinate transformation logic in single location
4. Test with displays that have elements at known positions

**Detection:**
- Graphics appear upside-down
- Elements positioned relative to wrong corner
- Transformations produce unexpected results

**Phase:** Address in Phase 1 (coordinate system foundation)

**Sources:** [Computer Graphics Coordinate Systems](https://www.cs.uic.edu/~jbell/CourseNotes/ComputerGraphics/Coordinates.html), [LearnOpenGL Coordinates](https://learnopengl.com/Getting-started/Coordinate-Systems)

---

### Pitfall 10: Missing Gem Placeholder Strategy

**What goes wrong:** When Gem definitions aren't found, converter either crashes, produces empty space, or produces no indication of the problem.

**Why it happens:**
- Not all Gem definitions may be in database
- Gem might reference external libraries
- File corruption or incomplete data

**Prevention:**
1. Define explicit placeholder rendering (visible box with Gem name)
2. Generate dependency report listing all unresolved references
3. Make placeholders visually obvious but not ugly
4. Include Gem name/ID in placeholder for debugging

```svg
<!-- Placeholder for unresolved Gem -->
<g class="gem-placeholder" data-gem-id="TankLevel_Display">
  <rect x="0" y="0" width="100" height="50"
        fill="#333" stroke="#f00" stroke-dasharray="4"/>
  <text x="50" y="25" text-anchor="middle" fill="#f00" font-size="10">
    Missing: TankLevel_Display
  </text>
</g>
```

**Detection:**
- Blank spaces in output where equipment should be
- No error messages but incomplete graphics
- Converter succeeds but output looks wrong

**Phase:** Address in Phase 3 (Gem resolution)

---

## Minor Pitfalls

Mistakes that cause annoyance but are fixable without major rework.

---

### Pitfall 11: Inconsistent Style Reference Resolution

**What goes wrong:** `GL.Library.*` references resolve inconsistently or with wrong defaults.

**Prevention:**
1. Create centralized style resolution function
2. Log all unresolved references with defaults used
3. Make defaults configurable
4. Document what defaults mean

**Phase:** Phase 2 (styling)

---

### Pitfall 12: Text Baseline Alignment Issues

**What goes wrong:** Text positioned correctly by coordinates but appears offset vertically due to baseline differences.

**Prevention:**
1. Use `dominant-baseline="middle"` or `alignment-baseline="middle"` for centered text
2. Understand SVG text baseline model
3. Test with multi-line text and different font sizes

**Phase:** Phase 2 (text rendering)

---

### Pitfall 13: Output File Path/Naming Collisions

**What goes wrong:** Multiple AHC files with same name in different folders overwrite each other.

**Prevention:**
1. Generate unique output filenames (include path hash or index)
2. Create folder structure mirroring input
3. Warn on potential collisions before overwriting

**Phase:** Phase 4 (output generation)

---

### Pitfall 14: Zstd Decompression Without Error Handling

**What goes wrong:** Corrupt compressed data in database crashes converter.

**Prevention:**
1. Wrap decompression in try/except
2. Skip corrupt files with warning
3. Validate decompressed data is valid XML before parsing

**Phase:** Phase 1 (database access)

---

### Pitfall 15: OpenDisplayByName Navigation Broken Links

**What goes wrong:** Inter-display navigation generates links to non-existent files.

**Prevention:**
1. Build display inventory before generating links
2. Mark links to missing displays visually
3. Generate link validation report
4. Use relative paths that work regardless of deployment location

**Phase:** Phase 4 (navigation)

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| XML Parsing | Memory exhaustion, malformed XML | Use iterparse with clearing, wrap in try/except |
| Coordinate Conversion | EMU precision loss, origin mismatch | Establish conventions in Phase 1, single conversion point |
| Color Handling | ARGB/RGBA confusion | Create and test conversion function early |
| SVG Generation | Namespace omission, path edge cases | Use library for paths, always include xmlns |
| Text Rendering | Font fallback, baseline alignment | Build font mapping table, test with real displays |
| Gem Resolution | Recursion overflow, missing definitions | Depth limit, cycle detection, placeholder strategy |
| Cross-Browser | Rendering differences | Test in all major browsers throughout development |
| Output Generation | File collisions, broken links | Unique naming, link validation |

---

## Validation Strategy

To detect pitfalls early, implement these checks:

### Phase 1 Exit Criteria
- [ ] EMU conversion produces expected pixel values for known inputs
- [ ] Color conversion handles #AARRGGBB correctly
- [ ] XML parsing handles largest file in database without memory issues
- [ ] Coordinate origin documented and verified

### Phase 2 Exit Criteria
- [ ] SVG output validates against SVG schema
- [ ] Test display renders in Chrome, Firefox, Safari, Edge
- [ ] All GL.Library references produce documented fallbacks
- [ ] Font fallback produces acceptable appearance

### Phase 3 Exit Criteria
- [ ] Deeply nested Gems (10+ levels) don't stack overflow
- [ ] Circular Gem references detected and handled
- [ ] Missing Gems produce visible placeholders
- [ ] Dependency report generated for unresolved references

### Phase 4 Exit Criteria
- [ ] Visual regression test against sample displays
- [ ] All inter-display links validated
- [ ] Output files have unique names
- [ ] Works offline (no external dependencies in output)

---

## Sources

### High Confidence (Official Documentation)
- [MDN SVG Paths Documentation](https://developer.mozilla.org/en-US/docs/Web/SVG/Tutorials/SVG_from_scratch/Paths)
- [openpyxl Units Documentation](https://openpyxl.readthedocs.io/en/stable/api/openpyxl.utils.units.html)
- [Chrome Developer Blog: Font Fallbacks](https://developer.chrome.com/blog/font-fallbacks)

### Medium Confidence (Multiple Sources Agree)
- [CSS-Tricks: 6 Common SVG Fails](https://css-tricks.com/6-common-svg-fails-and-how-to-fix-them/)
- [CSS-Tricks: 5 Gotchas for SVG in Production](https://css-tricks.com/gotchas-on-getting-svg-into-production/)
- [EMU Conversion Article](https://startbigthinksmall.wordpress.com/2010/01/04/points-inches-and-emus-measuring-units-in-office-open-xml/)
- [Una Kravets: SVG Browser Inconsistencies](https://una.im/weird-svg-issues)

### Low Confidence (Single Source / General Patterns)
- [AVEVA Industrial Graphics Migration Discussion](https://community.aveva.com/heroes-hq/f/aveva-intouch-hmi/83318/migrating-from-legacy-graphics-to-industrial-graphics)
- [Control Engineering: HMI Migration](https://www.controleng.com/hmi-scada-systems-upgrade-your-migration/)
- [Python Bug Tracker: ElementTree Memory Issues](https://bugs.python.org/issue35502)
