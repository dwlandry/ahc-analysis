# Roadmap: AHC-to-HTML5 Converter v1.1

**Milestone:** v1.1 Rendering Accuracy
**Goal:** Make Manifold_1000.di.ahc render correctly compared to Manifold_1000.png
**Phases:** 5-7 (continuing from v1.0)

## Phase 5: New Element Types ✓

**Goal:** Implement renderers for Connector, EmbeddedGem, Ellipse, and Button elements

**Status:** Complete (2026-02-05)

**Plans:** 2 plans

Plans:
- [x] 05-01-PLAN.md — Connector and Ellipse (model, parser, renderer)
- [x] 05-02-PLAN.md — EmbeddedGem and Button (model, parser, renderer)

**Requirements:**
- ELEM-01: Render Connector elements
- ELEM-02: Render EmbeddedGem elements
- ELEM-03: Render Ellipse elements
- ELEM-04: Render Button elements

**Success Criteria:**
1. Connector elements render as polylines following SegmentCollection points
2. EmbeddedGem elements render their contained children
3. Ellipse elements render as SVG ellipses with correct dimensions
4. Button elements render as rectangles with labels
5. Element counts in Manifold_1000 drop from 314 unknown to <10

**Approach:**
- Connector: Parse SegmentCollection/SegmentPoint, render as SVG polyline with stroke
- EmbeddedGem: Similar to Gem but definition is inline (Children), not external reference
- Ellipse: SVG ellipse with cx/cy/rx/ry from position and dimensions
- Button: Rectangle with Text child, handle interaction metadata

---

## Phase 6: Directory-Based Resolution ✓

**Goal:** Resolve Gem definitions and StandardValue styles from loose .ahc files in Jefferson export

**Status:** Complete (2026-02-05)

**Plans:** 2 plans

Plans:
- [x] 06-01-PLAN.md — DirectoryResolver for Gems and Styles (index building, resolution classes)
- [x] 06-02-PLAN.md — Display BackgroundColor and HTML integration

**Requirements:**
- RESV-01: Directory-based resolver for Gem definitions
- RESV-02: Directory-based resolver for StandardValue styles
- RESV-03: GL.Library.* color references resolve correctly
- RESV-04: Gem definitions resolve from .gc.ahc files
- THEM-01: Display BackgroundColor respected
- THEM-02: Default colors from StandardValue files

**Success Criteria:**
1. DirectoryResolver class scans export folder for .gc.ahc and .sv.ahc files
2. Gem elements resolve to their definitions (236 in Manifold_1000)
3. GL.Library.S_PipeColor resolves to #FF6B8DAF (steel blue)
4. GL.Library.S_DispBackColor resolves to #FFE0E2EB (light blue-gray)
5. Display background is light blue, not dark theme default

**Approach:**
- Build filename index on first access (Library_*.gc.ahc → Library.*)
- StandardValue files contain color values in Value/SolidColorBrush/Color
- Pass DirectoryResolver to RenderContext
- html.py uses resolved BackgroundColor or default

---

## Phase 7: Verification & Polish ✓

**Goal:** Verify Manifold_1000 renders correctly, fix remaining issues

**Status:** Complete (2026-02-06)

**Plans:** 2 plans

Plans:
- [x] 07-01-PLAN.md — Verification test suite and visual sign-off (created infrastructure, identified gaps)
- [x] 07-02-PLAN.md — Gap closure: fix double-push bug, strengthen tests, re-verify (PASSED)

**Requirements:**
- VERF-01: Visual match to Manifold_1000.png
- VERF-02: No unknown element placeholders
- VERF-03: Pipe colors correct
- VERF-04: Background color correct

**Success Criteria:**
1. Side-by-side comparison shows matching layout
2. Element type distribution: 0 UnknownElement (was 314)
3. Pipe lines are steel blue (#6B8DAF)
4. Background is light blue-gray (#E0E2EB)
5. Well columns visible on left
6. Manifold grid visible in center
7. Control panels visible on right

**Approach:**
- Create automated verification tests (VERF-02, VERF-03, VERF-04)
- Render Manifold_1000.html to output/verification/
- Human visual verification checkpoint (VERF-01)
- Document intentional differences from DeltaV rendering

---

## Phase Dependencies

```
Phase 5 (Elements) → Phase 6 (Resolution) → Phase 7 (Verification)
```

- Phase 6 depends on Phase 5: Need element types before resolving their content
- Phase 7 depends on Phase 6: Need resolution working to verify output

## Timeline

| Phase | Estimated Plans | Focus |
|-------|-----------------|-------|
| 5 | 2 | New element renderers |
| 6 | 2 | Directory resolver |
| 7 | 2 | Verification + gap closure |

**Total:** 6 plans for v1.1

---
*Roadmap created: 2026-02-05*
*Phase 5 planned: 2026-02-05*
*Phase 6 planned: 2026-02-05*
*Phase 7 planned: 2026-02-05*
