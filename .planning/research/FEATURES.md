# Feature Landscape: AHC-to-HTML5 Industrial Graphics Converter

**Domain:** Industrial HMI/SCADA Graphics Format Conversion
**Target:** DeltaV Live AHC to HTML5 Static Graphics
**Audience:** Corporate executives, investment teams viewing plant overviews
**Researched:** 2026-02-04
**Confidence:** MEDIUM (based on WebSearch with multiple corroborating sources)

---

## Table Stakes

Features users expect from a professional graphics converter. Missing = product feels incomplete or untrustworthy.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Visual Fidelity** | Output must match source appearance closely | High | Users compare side-by-side; any deviation undermines trust |
| **Shape Rendering** | Basic shapes (rectangles, ellipses, lines, polygons) | Medium | Foundation of all industrial graphics |
| **Text Rendering** | Accurate text positioning, fonts, sizes | Medium | Critical for labels, values, equipment IDs |
| **Color Accuracy** | Fill colors, stroke colors, gradients | Low | Must match original palette exactly |
| **Grouping/Layering** | Preserve visual hierarchy from source | Medium | Z-order matters for overlapping elements |
| **Missing Component Reporting** | Clear report of what couldn't be converted | Medium | Users need actionable list, not silent failures |
| **Placeholder Graphics** | Visual indicator where components are missing | Low | Red box with "?" better than invisible gap |
| **Batch Processing** | Convert multiple AHC files in one run | Medium | Manual one-at-a-time is unacceptable for production |
| **Consistent Output** | Same input always produces same output | Low | Deterministic behavior for trust |
| **Clean HTML5 Output** | Valid, well-structured HTML/SVG | Low | Must render correctly across browsers |
| **Basic Documentation** | How to use, what's supported | Low | Users shouldn't have to guess |

### Visual Fidelity Details

Per ISA-101 and high-performance HMI standards, industrial graphics must maintain:
- **Clarity**: Easy to read, intuitive, free of clutter
- **Consistency**: Same visual language throughout
- **Color discipline**: Gray/muted for normal, bright only for critical (though for static export, this is less critical)

Sources:
- [ISA 101 High Performance HMI - Adroit Technologies](https://adroit-europe.com/hphmi)
- [HMI Design Best Practices - Dataparc](https://www.dataparc.com/blog/hmi-design-best-practices-complete-guide/)

---

## Differentiators

Features that set the product apart. Not expected, but valued. These create competitive advantage.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Inter-Display Navigation** | Clickable links between converted displays | Medium | Preserves plant hierarchy navigation; high value for executives browsing |
| **Scalable Vector Output (SVG)** | Crisp at any zoom level | Medium | SVG > Canvas for this use case; resolution independence |
| **Component Library Extensibility** | Users can add custom component definitions | High | Handles proprietary/custom DeltaV components |
| **Conversion Report** | Detailed JSON/HTML report of conversion results | Medium | Supports, warnings, errors, statistics |
| **CSS Theming** | Customizable colors/styles post-conversion | Medium | Corporate branding, dark/light modes |
| **Single HTML File Output** | All assets embedded, no external dependencies | Medium | Easy sharing, no "broken image" issues |
| **Responsive Scaling** | Graphics scale to browser window | Medium | Works on projectors, large displays, mobile |
| **Command-Line Interface** | Scriptable for automation pipelines | Low | CI/CD integration, scheduled conversions |
| **Configuration File** | Project-level settings (paths, mappings, options) | Low | Reproducible builds |
| **Progress Feedback** | Progress bar/log for batch operations | Low | Users know it's working on large batches |

### Why SVG Over Canvas

For industrial graphics conversion, SVG is strongly recommended:

| Factor | SVG | Canvas |
|--------|-----|--------|
| Scalability | Infinite, crisp at any zoom | Pixelates on zoom |
| DOM Access | Each element addressable | Single bitmap |
| CSS Styling | Full support | Limited |
| Interactivity | Click events on shapes | Manual hit detection |
| File Size | Smaller for vector content | Larger for equivalent quality |
| Best For | Engineering diagrams, organizational charts | Real-time rendering, games |

Sources:
- [SVG vs Canvas - JointJS](https://www.jointjs.com/blog/svg-versus-canvas)
- [Canvas vs SVG - SitePoint](https://www.sitepoint.com/canvas-vs-svg/)

### Inter-Display Navigation Value

DeltaV graphics use hierarchical navigation (plant overview -> area -> unit -> equipment). Preserving these links in HTML5 output means:
- Executives can browse naturally as they would in DeltaV Live
- No need to manually open specific files
- Plant context is maintained

This single feature likely provides the most value differentiation for the executive/investment audience.

---

## Anti-Features

Features to explicitly NOT build. Common mistakes in this domain or scope creep risks.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| **Live Data Integration in v1** | Massive scope increase; requires OPC servers, authentication, real-time updates | Design for static snapshots; add data layer in v2+ |
| **Animation Support** | Per ISA-101, animation distracts operators; also complex to implement | Static snapshots only; document as intentional |
| **Interactive Controls** | Buttons, sliders, input fields add complexity; static view doesn't need them | Render as static visuals; no interactivity |
| **Full HMI Runtime** | Building a runtime is a multi-year project (see Ignition, WonderWare) | Build a converter, not a runtime |
| **DeltaV Component Emulation** | Attempting to perfectly replicate complex DeltaV components is unbounded | Render recognizable approximation; report differences |
| **Custom Scripting Engine** | DeltaV scripts would need full interpreter | Ignore scripts; document in conversion report |
| **Multi-Format Input** | Supporting iFix, WinCC, etc. fragments focus | AHC only in v1; architecture for extensibility |
| **WYSIWYG Editor** | Users can edit converted graphics | Output is read-only; re-convert from source for changes |
| **Pixel-Perfect Reproduction** | Chasing 100% fidelity leads to endless edge cases | Target 95%+ visual fidelity; document known differences |
| **Real-Time Zoom/Pan** | Complex viewport management | Browser-native zoom is sufficient |

### Why No Live Data in v1

DeltaV Live itself provides HTML5 with live data via OPC-UA integration. Building this requires:
- OPC-UA client implementation
- Authentication/authorization
- Secure network connectivity
- Real-time update protocol
- Error handling for disconnections
- Data caching and refresh logic

This is a separate product, not a feature. Static HTML5 output serves the stated use case (executives viewing overviews) without this complexity.

Sources:
- [DeltaV Live natively supports HTML5 - Emerson](https://www.emerson.com/en-us/automation/control-and-safety-systems/distributed-control-systems-dcs/deltav-distributed-control-system/deltav-live)
- [Common Project Mistakes - Inductive Automation](https://inductiveautomation.com/resources/article/the-3-most-common-design-mistakes-for-hmi-scada-projects)

---

## Feature Dependencies

```
Core Parsing
    |
    +---> Shape Rendering ---> Text Rendering ---> Color Accuracy
    |
    +---> Component Recognition ---> Missing Component Reporting
    |                            |
    |                            +---> Placeholder Graphics
    |
    +---> Display Linking ---> Inter-Display Navigation
    |
    +---> Single File Output
          |
          +---> CSS Theming (optional enhancement)
          |
          +---> Responsive Scaling (optional enhancement)

Batch Processing ---> Progress Feedback
                  |
                  +---> Conversion Report
```

### Critical Path

1. **Core Parsing** - Must understand AHC XML structure
2. **Shape Rendering** - Basic visual output
3. **Text Rendering** - Labels and values
4. **Missing Component Handling** - Graceful degradation
5. **Single File Output** - Usable deliverable

Everything else builds on this foundation.

---

## MVP Recommendation

For MVP (Minimum Viable Product), prioritize:

### Must Have (Table Stakes)
1. **Visual Fidelity** - Shapes, text, colors render correctly
2. **Missing Component Reporting** - Clear actionable output
3. **Placeholder Graphics** - No invisible gaps
4. **Batch Processing** - Handle multiple files
5. **Clean HTML5/SVG Output** - Works in modern browsers

### Should Have (High-Value Differentiators)
1. **Inter-Display Navigation** - Preserves plant hierarchy
2. **Single HTML File Output** - Easy sharing
3. **Conversion Report** - JSON summary of results
4. **Command-Line Interface** - Basic scriptability

### Defer to Post-MVP
- **CSS Theming** - Nice but not essential for initial value
- **Component Library Extensibility** - Wait to see what components are actually needed
- **Responsive Scaling** - Browser zoom works initially
- **Configuration File** - Command-line args sufficient for v1

### Explicitly Out of Scope
- Live data integration
- Animation
- Interactive controls
- Multi-format input
- WYSIWYG editing

---

## Competitive Landscape Reference

### Commercial Tools

| Tool | Approach | Relevant Features |
|------|----------|-------------------|
| **DeltaV Live** (Emerson) | Native HTML5 HMI | The source system; sets visual expectations |
| **Ignition Perspective** | React-based web HMI | Unlimited clients, mobile-first, SVG support |
| **AVEVA InTouch** | Traditional HMI with web access | SVG animations, resolution flexibility |
| **SCADAvis.io** | SVG-based web visualization | Tag-based data linking, Inkscape editor |
| **FUXA** | Open-source web SCADA | SVG widgets, Node.js backend, MIT license |

### Key Takeaways from Competitors

1. **SVG is the standard** - All modern web HMI tools use SVG
2. **Resolution independence matters** - Must work on plant floor and boardroom
3. **Navigation is expected** - Hierarchical display linking is table stakes in full HMI
4. **Static export is niche** - Most tools focus on runtime, not conversion

Sources:
- [SCADAvis.io](https://scadavis.io/)
- [FUXA - GitHub](https://github.com/frangoteam/FUXA)
- [Ignition Perspective Module](https://inductiveautomation.com/ignition/modules/perspective)

---

## Quality Metrics

How to measure if features are "done":

| Feature | Success Metric |
|---------|----------------|
| Visual Fidelity | Side-by-side comparison passes visual inspection for 95% of elements |
| Text Rendering | All text readable, positioned within 2px of original |
| Color Accuracy | Hex colors match exactly |
| Missing Components | Report lists all unrecognized components with source line numbers |
| Batch Processing | 100 files complete without manual intervention |
| Navigation | All inter-display links work, no broken links |
| Single File | HTML opens standalone, no external file requests |

---

## Sources

### Official Documentation
- [DeltaV Live Product Data Sheet](https://www.emerson.com/documents/automation/product-data-sheet-deltav-live-deltav-en-3869350.pdf) - Emerson, February 2025

### Industry Standards
- [ISA-101 Series of Standards](https://www.isa.org/standards-and-publications/isa-standards/isa-101-standards) - ISA
- [ISA 101 High Performance HMI - Adroit Technologies](https://adroit-europe.com/hphmi)

### Best Practices
- [The 3 Most Common Design Mistakes - Inductive Automation](https://inductiveautomation.com/resources/article/the-3-most-common-design-mistakes-for-hmi-scada-projects)
- [HMI Design Best Practices - Dataparc](https://www.dataparc.com/blog/hmi-design-best-practices-complete-guide/)
- [Essential features for rapid HMI/SCADA development - AVEVA](https://www.aveva.com/en/perspectives/blog/essential-features-for-rapid-hmi-scada-development/)

### Technology Comparisons
- [SVG vs Canvas - JointJS](https://www.jointjs.com/blog/svg-versus-canvas)
- [Canvas vs SVG - SitePoint](https://www.sitepoint.com/canvas-vs-svg/)

### Open Source Reference
- [SCADAvis.io](https://scadavis.io/)
- [FUXA - GitHub](https://github.com/frangoteam/FUXA)

### Migration Guidance
- [DeltaV Live Graphics Conversion Services - Puffer](https://www.puffer.com/services/control-system-services/deltav-services/deltav-live-graphics-conversion-services/)
- [Overcome Five Major SCADA Migration Concerns - Corso Systems](https://corsosystems.com/posts/corso-systems-can-help-you-overcome-five-major-scada-migration-concerns)
