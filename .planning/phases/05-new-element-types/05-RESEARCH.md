# Phase 5: New Element Types - Research

**Researched:** 2026-02-05
**Domain:** AHC element parsing and SVG rendering (internal codebase)
**Confidence:** HIGH

## Summary

This phase implements four new AHC element types: Connector (pipe routing), EmbeddedGem (inline component definitions), Ellipse (oval shapes), and Button (interactive UI). The codebase follows established patterns for element handlers (parsing) and renderers (SVG output), making implementation straightforward.

Key findings from codebase analysis:
- **Connector**: 708 instances in Manifold_1000. Similar to Line but always uses SegmentCollection. Render as SVG polyline with transform.
- **EmbeddedGem**: 65 instances. Like Gem but definition is inline via Children element, not external reference. Render children directly.
- **Ellipse**: 49 instances. Standard properties (x, y, width, height, fill, stroke). Render as SVG ellipse element.
- **Button**: 2 instances. Rectangle with Label text. Width/Height may be GL.* references requiring default handling.

**Primary recommendation:** Follow existing patterns exactly - add dataclass to `models/elements.py`, handler to `parser/element_handlers.py`, renderer to appropriate module. Connector is highest priority (708 instances).

## Standard Stack

No new dependencies required. Uses existing codebase components:

### Core
| Component | Location | Purpose | Pattern Reference |
|-----------|----------|---------|-------------------|
| `svg` library | pip installed | SVG element generation | `svg.Polyline`, `svg.Ellipse` |
| `lxml.etree` | pip installed | XML parsing | `get_property_value`, `get_segment_points` |
| dataclasses | stdlib | Element models | `Rectangle`, `Line` |

### Existing Patterns to Follow
| Pattern | Example File | What It Does |
|---------|--------------|--------------|
| Element Model | `models/elements.py` | Dataclass with `element_type` literal |
| Parse Handler | `parser/element_handlers.py` | `@register_handler("Tag")` decorator |
| Renderer | `renderer/shapes.py` | `@register_renderer("Type")` decorator |
| Property Parser | `parser/property_parser.py` | `get_color_property`, `get_segment_points` |

## Architecture Patterns

### Recommended Implementation Order

1. **Connector** (highest impact - 708 instances in Manifold_1000)
2. **EmbeddedGem** (65 instances, may reduce unknown count further)
3. **Ellipse** (49 instances, simplest implementation)
4. **Button** (2 instances, similar to Rectangle+Text)

### Pattern 1: Element Model Definition

Add to `src/ahc_parser/models/elements.py`:

```python
# Source: Existing Line model pattern
@dataclass
class Connector(BaseElement):
    """Connector element for pipe routing with polyline segments."""
    element_type: Literal["Connector"] = field(default="Connector", init=False)
    line_color: ColorProperty = None
    line_thickness: ThicknessProperty = None
    segment_points: List[Tuple[int, int]] = field(default_factory=list)
    # Optional arrow properties (visual only, not required for Phase 5)
    arrow_start_size: str = ""
    arrow_end_size: str = ""
```

### Pattern 2: Parse Handler Registration

Add to `src/ahc_parser/parser/element_handlers.py`:

```python
# Source: Existing Line handler pattern
@register_handler("Connector")
def _parse_connector(elem: etree._Element, warnings: List[ParseWarning]) -> Connector:
    line_color, line_ref = get_color_property(elem, "LineColor")

    return Connector(
        name=elem.get("Name", "Unnamed_Connector"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=get_int_property(elem, "Width"),
        height=get_int_property(elem, "Height"),
        line_color=line_color or line_ref,
        line_thickness=get_int_property(elem, "LineThickness") or get_str_property(elem, "LineThickness") or None,
        segment_points=get_segment_points(elem),
    )
```

### Pattern 3: Renderer Registration

Add to `src/ahc_parser/renderer/shapes.py`:

```python
# Source: Existing Line with segment_points pattern
@register_renderer("Connector")
def render_connector(conn: Connector, ctx: RenderContext) -> svg.Element:
    """Render Connector as polyline with transform."""
    stroke = ctx.resolve_color(conn.line_color, ctx.default_stroke)
    stroke_width = _resolve_stroke_width(conn.line_thickness, ctx)

    if not conn.segment_points:
        return svg.G(id=conn.name)  # Empty connector

    points = [
        (ctx.to_pixels(px), ctx.to_pixels(py))
        for px, py in conn.segment_points
    ]

    x, y = ctx.to_position(conn.x, conn.y)

    return svg.Polyline(
        points=points,
        fill="none",
        stroke=stroke,
        stroke_width=stroke_width,
        transform=[svg.Translate(x, y)],
        id=conn.name,
    )
```

### AHC XML Structures

**Connector** (verified from Manifold_1000.di.ahc):
```xml
<Connector Name="Connector232">
  <ArrowEndSize><Value>Large</Value></ArrowEndSize>
  <ArrowStartSize><Value>Large</Value></ArrowStartSize>
  <ConnectorEndSegmentDirection><Value>Up</Value></ConnectorEndSegmentDirection>
  <ConnectorStartSegmentDirection><Value>Up</Value></ConnectorStartSegmentDirection>
  <Height><Value>353551</Value></Height>
  <LineColor><Reference>GL.Library.S_PipeColor</Reference></LineColor>
  <LineThickness><Value>27432</Value></LineThickness>
  <SegmentCollection>
    <Value>
      <SegmentRangedCollection>
        <LineSegment><SegmentPoint>228392, 0</SegmentPoint></LineSegment>
        <LineSegment><SegmentPoint>228392, 353551</SegmentPoint></LineSegment>
        <LineSegment><SegmentPoint>0, 353551</SegmentPoint></LineSegment>
      </SegmentRangedCollection>
    </Value>
  </SegmentCollection>
  <Width><Value>228392</Value></Width>
  <X><Value>5000346</Value></X>
  <Y><Value>2891704</Value></Y>
</Connector>
```

**EmbeddedGem** (verified from P1000.cd.ahc):
```xml
<EmbeddedGem Name="SpeedNoWrite_1">
  <GemVersion><Value>1.0</Value></GemVersion>
  <Height><Value>202692</Value></Height>
  <Width><Value>1778834</Value></Width>
  <X><Value>482183</Value></X>
  <Y><Value>1360632</Value></Y>
  <ConfigurationPane>...</ConfigurationPane>  <!-- Metadata, not rendered -->
  <Children>
    <DataLink Name="dl2302A">...</DataLink>
    <Gem Name="CD_DETAIL1" Definition="Library.CD_DETAIL">...</Gem>
  </Children>
</EmbeddedGem>
```

**Ellipse** (verified from AlarmFilter.di.ahc):
```xml
<Ellipse Name="ToggleBackColor">
  <FillColor><Reference>GL.Library.S_InfoLightColor</Reference></FillColor>
  <Height><Value>274320</Value></Height>
  <LineColor><Value><SolidColorBrush><Color>#FFFFFF</Color></SolidColorBrush></Value></LineColor>
  <LineThickness><Reference>GL.Library.S_LightLine</Reference></LineThickness>
  <Width><Value>274320</Value></Width>
  <X><Value>246634</Value></X>
  <Y><Value>113284</Value></Y>
</Ellipse>
```

**Button** (verified from $Std_ESig_Confirm_Dlg.cd.ahc):
```xml
<Button Name="Button1">
  <FillColor><Reference>GL.Library.S_ButtonColor</Reference></FillColor>
  <Font><Reference>GL.Library.S_ButtonFont</Reference></Font>
  <Foreground><Reference>GL.Library.S_InfoTextColor</Reference></Foreground>
  <Height><Reference>GL.Library.S_ButtonHeight</Reference></Height>  <!-- Note: Reference, not Value! -->
  <Label><Reference>GL.Library.$Std_OkTxt</Reference></Label>
  <LineColor><Reference>GL.Library.S_InfoLightColor</Reference></LineColor>
  <LineThickness><Reference>GL.Library.S_LightLine</Reference></LineThickness>
  <X><Value>698500</Value></X>
  <Y><Value>4730750</Value></Y>
  <Interactions>...</Interactions>  <!-- Scripting, not rendered -->
</Button>
```

### Anti-Patterns to Avoid

- **Don't create new files for single renderers** - Add to existing shapes.py and containers.py
- **Don't duplicate get_segment_points()** - Reuse existing function from property_parser.py
- **Don't ignore reference properties** - Button Height/Width can be GL.* references (parse as string, use defaults in renderer)

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Segment point parsing | Custom XML walker | `get_segment_points()` | Already handles format |
| EMU to pixel conversion | Manual math | `ctx.to_pixels()` | Consistent precision |
| Color resolution | Direct value extraction | `ctx.resolve_color()` | Handles GL.* references |
| Transform positioning | Manual coordinate calc | `svg.Translate()` | Standard SVG pattern |

## Common Pitfalls

### Pitfall 1: Button Width/Height as References
**What goes wrong:** Button can have `<Height><Reference>GL.Library.S_ButtonHeight</Reference></Height>` instead of a numeric value
**Why it happens:** Buttons are often styled via library references
**How to avoid:** Parse handler must handle both `get_int_property` returning 0 AND check for `get_str_property` returning reference string. Renderer uses sensible defaults when dimensions are 0 or reference strings.
**Warning signs:** Buttons render as 0x0 or throw on int conversion

### Pitfall 2: EmbeddedGem vs Gem Confusion
**What goes wrong:** Treating EmbeddedGem like Gem and looking for external definition
**Why it happens:** Similar names, different structure
**How to avoid:** EmbeddedGem has inline `<Children>` element. Parse children directly, no resolver lookup needed.
**Warning signs:** "Definition not found" errors for EmbeddedGem

### Pitfall 3: Connector vs Line Segment Format
**What goes wrong:** Assuming segment_points work identically to Line
**Why it happens:** Both use SegmentCollection
**How to avoid:** Same parsing function works, but Connectors may have more complex segment arrangements (multiple segments forming right-angle paths). Verify with test renders.
**Warning signs:** Pipe routing looks wrong, segments don't connect

### Pitfall 4: Ellipse SVG Attributes
**What goes wrong:** Using x/y/width/height instead of cx/cy/rx/ry
**Why it happens:** SVG ellipse uses center-point + radii, not corner + dimensions
**How to avoid:** Convert: `cx = x + width/2`, `cy = y + height/2`, `rx = width/2`, `ry = height/2`
**Warning signs:** Ellipses positioned wrong or wrong size

## Code Examples

### Ellipse Renderer (with position conversion)
```python
# SVG ellipse uses center point and radii
@register_renderer("Ellipse")
def render_ellipse(ell: Ellipse, ctx: RenderContext) -> svg.Element:
    x, y = ctx.to_position(ell.x, ell.y)
    w = ctx.to_pixels(ell.width)
    h = ctx.to_pixels(ell.height)

    # Convert corner+dimensions to center+radii
    cx = x + w / 2
    cy = y + h / 2
    rx = w / 2
    ry = h / 2

    fill = ctx.resolve_color(ell.fill_color, "none")
    stroke = ctx.resolve_color(ell.line_color, "none")
    stroke_width = _resolve_stroke_width(ell.line_thickness, ctx)

    return svg.Ellipse(
        cx=cx, cy=cy, rx=rx, ry=ry,
        fill=fill, stroke=stroke, stroke_width=stroke_width,
        id=ell.name,
    )
```

### EmbeddedGem Handler (inline children)
```python
@register_handler("EmbeddedGem")
def _parse_embedded_gem(elem: etree._Element, warnings: List[ParseWarning]) -> EmbeddedGem:
    children = []
    children_elem = elem.find("Children")
    if children_elem is not None:
        for child in children_elem:
            parsed = parse_element(child, warnings)
            children.append(parsed)

    return EmbeddedGem(
        name=elem.get("Name", "Unnamed_EmbeddedGem"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=get_int_property(elem, "Width"),
        height=get_int_property(elem, "Height"),
        children=children,
    )
```

### EmbeddedGem Renderer (like Group, but simpler)
```python
@register_renderer("EmbeddedGem")
def render_embedded_gem(gem: EmbeddedGem, ctx: RenderContext) -> svg.Element:
    """Render EmbeddedGem by rendering its inline children."""
    x = ctx.to_pixels(gem.x)
    y = ctx.to_pixels(gem.y)

    child_ctx = ctx.child_context(gem.x, gem.y)

    children = []
    for child in gem.children:
        rendered = render_element(child, child_ctx)
        if rendered is not None:
            children.append(rendered)

    return svg.G(
        id=gem.name,
        class_=["embedded-gem"],
        transform=[svg.Translate(x, y)],
        elements=children,
    )
```

### Button Handler (with reference dimension handling)
```python
@register_handler("Button")
def _parse_button(elem: etree._Element, warnings: List[ParseWarning]) -> Button:
    fill_color, fill_ref = get_color_property(elem, "FillColor")
    line_color, line_ref = get_color_property(elem, "LineColor")
    fg_color, fg_ref = get_color_property(elem, "Foreground")

    # Handle width/height as either int or reference
    width = get_int_property(elem, "Width")
    height = get_int_property(elem, "Height")
    # If 0, might be a reference - store for later default handling
    width_ref = get_str_property(elem, "Width") if width == 0 else None
    height_ref = get_str_property(elem, "Height") if height == 0 else None

    return Button(
        name=elem.get("Name", "Unnamed_Button"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=width,
        height=height,
        fill_color=fill_color or fill_ref,
        line_color=line_color or line_ref,
        foreground=fg_color or fg_ref,
        label=get_str_property(elem, "Label") or None,
        # Store reference info for warning generation
        width_reference=width_ref,
        height_reference=height_ref,
    )
```

## State of the Art

| Old Approach | Current Approach | Impact |
|--------------|------------------|--------|
| Parse unknown as UnknownElement | Dedicated handlers per type | Clean models, better rendering |
| Render unknown as placeholder | Type-specific SVG output | Visual accuracy |

**Deprecated/outdated:** None - this is new implementation following established patterns.

## Open Questions

1. **Arrow rendering for Connectors**
   - What we know: Connectors have ArrowStartSize/ArrowEndSize properties (Large/Small/None)
   - What's unclear: How to render SVG arrow markers
   - Recommendation: Defer arrow rendering to future work. Render polylines without arrows first - they'll still look correct for pipe routing.

2. **Button interaction scripting**
   - What we know: Buttons have `<Interactions>` with JavaScript-like code
   - What's unclear: Whether we need to preserve this metadata
   - Recommendation: Ignore Interactions element for Phase 5. Static HTML rendering doesn't need script execution.

3. **EmbeddedGem ConfigurationPane**
   - What we know: EmbeddedGems have complex metadata in ConfigurationPane
   - What's unclear: Whether any of it affects rendering
   - Recommendation: Parse Children only, ignore ConfigurationPane. It appears to be design-time metadata.

## Sources

### Primary (HIGH confidence)
- `src/ahc_parser/models/elements.py` - Existing element model patterns
- `src/ahc_parser/parser/element_handlers.py` - Existing parse handler patterns
- `src/ahc_parser/renderer/shapes.py` - Existing shape renderer patterns
- `samples/Jefferson-FullExport/Manifold_1000.di.ahc` - Connector/EmbeddedGem XML structure
- `samples/Jefferson-FullExport/AlarmFilter.di.ahc` - Ellipse XML structure
- `samples/Jefferson-FullExport/$Std_ESig_Confirm_Dlg.cd.ahc` - Button XML structure

### Element Counts (Manifold_1000.di.ahc)
- Connector: 708 instances
- EmbeddedGem: 65 instances
- Ellipse: 49 instances
- Button: 2 instances

## Metadata

**Confidence breakdown:**
- Element models: HIGH - Patterns established, just follow them
- Parse handlers: HIGH - XML structure verified from samples
- Renderers: HIGH - SVG output straightforward for all 4 types
- Pitfalls: HIGH - Based on actual XML samples showing edge cases

**Research date:** 2026-02-05
**Valid until:** Indefinite (internal codebase patterns)
