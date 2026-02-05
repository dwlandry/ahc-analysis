# Requirements: AHC-to-HTML5 Converter

**Defined:** 2026-02-05
**Core Value:** Reliably convert AHC files to visually impressive HTML5 graphics

## v1.1 Requirements — Rendering Accuracy

Requirements for Manifold_1000 to render correctly.

### Element Types

- [x] **ELEM-01**: Render Connector elements (pipe routing with SegmentCollection)
- [x] **ELEM-02**: Render EmbeddedGem elements (inline component definitions)
- [x] **ELEM-03**: Render Ellipse elements
- [x] **ELEM-04**: Render Button elements

### Resolution

- [x] **RESV-01**: Directory-based resolver scans loose .ahc files for Gem definitions
- [x] **RESV-02**: Directory-based resolver scans loose .sv.ahc files for StandardValue styles
- [x] **RESV-03**: GL.Library.* color references resolve to actual ARGB values
- [x] **RESV-04**: Gem definitions (Library.*) resolve from .gc.ahc files

### Theming

- [x] **THEM-01**: Display's BackgroundColor used instead of forced dark theme
- [x] **THEM-02**: Default colors from StandardValue files match DeltaV conventions

### Verification

- [ ] **VERF-01**: Manifold_1000.html visually matches Manifold_1000.png layout
- [ ] **VERF-02**: No red "Unknown Element" placeholders for Connector/EmbeddedGem/Ellipse/Button
- [ ] **VERF-03**: Pipe colors match (steel blue #6B8DAF)
- [ ] **VERF-04**: Background color matches (light blue-gray #E0E2EB)

## v2 Requirements

Deferred to future release.

### Live Data
- **DATA-01**: OPC data binding for DataLink elements
- **DATA-02**: Real-time value updates via WebSocket

### Polish
- **POLH-01**: CSS theming (dark/light mode toggle)
- **POLH-02**: Image element rendering

## Out of Scope

| Feature | Reason |
|---------|--------|
| Animations | ISA-101 discourages, adds complexity |
| Interactive controls | Static visualization focus |
| Mobile optimization | Desktop/presentation focus |
| Database population | Using loose files is simpler for this export |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| ELEM-01 | Phase 5 | Complete |
| ELEM-02 | Phase 5 | Complete |
| ELEM-03 | Phase 5 | Complete |
| ELEM-04 | Phase 5 | Complete |
| RESV-01 | Phase 6 | Complete |
| RESV-02 | Phase 6 | Complete |
| RESV-03 | Phase 6 | Complete |
| RESV-04 | Phase 6 | Complete |
| THEM-01 | Phase 6 | Complete |
| THEM-02 | Phase 6 | Complete |
| VERF-01 | Phase 7 | Failed |
| VERF-02 | Phase 7 | Failed |
| VERF-03 | Phase 7 | Failed |
| VERF-04 | Phase 7 | Failed |

**Coverage:**
- v1.1 requirements: 14 total
- Complete: 10 (71%)
- Failed verification: 4 (VERF-01 through VERF-04)

---
*Requirements defined: 2026-02-05*
*Last updated: 2026-02-05 — Phase 7 verification FAILED*
