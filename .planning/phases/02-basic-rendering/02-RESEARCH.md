# Phase 2: Basic Rendering - Research

**Researched:** 2026-02-04
**Domain:** SVG generation, HTML5 output, primitive element rendering
**Confidence:** HIGH

## Summary

Phase 2 transforms the parsed AHC data model (from Phase 1) into visual SVG embedded in self-contained HTML5 files. This involves rendering primitive shapes (rectangles, lines, triangles, freeform paths), text elements, and handling Group containers with correct z-order. Data-bound elements (DataLink) display placeholder values since live OPC integration is deferred.

The research confirms:
- **svg.py** is the recommended SVG generation library (type-safe, actively maintained, pure Python)
- **Inline SVG in HTML5** is the correct output approach (self-contained, full CSS/JS access, no external dependencies)
- **Painter's model z-order** matches AHC's ContainedElements order (first = bottom, last = top)
- **Industrial HMI conventions** favor clean sans-serif fonts, high-contrast colors, and minimal visual clutter
- EMU-to-pixel conversion at render time maintains precision established in Phase 1

**Primary recommendation:** Use svg.py to build SVG element trees, embed inline in HTML5 with CSS custom properties for theming, render elements in document order for correct z-order, and display DataLink elements with styled placeholder values.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| **svg.py** | 1.10.0 | SVG element generation | Type-safe, pure Python, actively maintained (Dec 2025), no runtime dependencies |
| **jinja2** | stdlib/3.x | HTML5 template rendering | Battle-tested templating, clean separation of structure and data |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| **pathlib** | stdlib | File path handling | Output file management |
| **dataclasses** | stdlib | Already in Phase 1 | Renderer configuration, render context |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| svg.py | drawsvg | More features (animation, Jupyter) but heavier, less type-safe |
| svg.py | svgwrite | Unmaintained since 2022, but more documentation |
| svg.py | string templates | Flexible but error-prone, no validation |
| jinja2 | f-strings | Works for simple cases but unwieldy for full HTML documents |

**Installation:**
```bash
pip install svg.py jinja2
```

## Architecture Patterns

### Recommended Project Structure
```
src/
  ahc_parser/
    renderer/
      __init__.py           # Public API: render_display(), RenderConfig
      svg_renderer.py       # SVG element generation
      element_renderers.py  # Per-element type renderers
      html_generator.py     # HTML5 document assembly
      styles.py             # Default colors, fonts, CSS generation
```

### Pattern 1: Renderer Registry (Mirrors Parser Registry)
**What:** Registry pattern dispatching rendering by element type, parallel to Phase 1 parser handlers.
**When to use:** All element rendering dispatch.
**Example:**
```python
# Source: Phase 1 pattern + architecture research
from typing import Dict, Callable, TYPE_CHECKING
import svg

if TYPE_CHECKING:
    from ..models.base import BaseElement

RenderHandler = Callable[['BaseElement', 'RenderContext'], svg.Element]
_renderers: Dict[str, RenderHandler] = {}

def register_renderer(element_type: str):
    """Decorator to register element renderers."""
    def decorator(handler: RenderHandler) -> RenderHandler:
        _renderers[element_type] = handler
        return handler
    return decorator

def render_element(element: 'BaseElement', ctx: 'RenderContext') -> svg.Element:
    """Render any element using registered handler."""
    handler = _renderers.get(element.element_type)
    if handler:
        return handler(element, ctx)
    return render_unknown(element, ctx)

@register_renderer("Rectangle")
def render_rectangle(rect: 'Rectangle', ctx: 'RenderContext') -> svg.Element:
    x, y = ctx.to_pixels(rect.x, rect.y)
    w, h = ctx.to_pixels(rect.width), ctx.to_pixels(rect.height)
    fill = ctx.resolve_color(rect.fill_color, default="none")
    stroke = ctx.resolve_color(rect.line_color, default="none")
    stroke_width = ctx.to_pixels(rect.line_thickness) if rect.line_thickness else 1

    return svg.Rect(
        x=x, y=y, width=w, height=h,
        fill=fill, stroke=stroke, stroke_width=stroke_width,
        id=rect.name
    )
```

### Pattern 2: Render Context (Carries Conversion State)
**What:** Context object carrying coordinate transformer, style resolver, and accumulated warnings.
**When to use:** Passed through all render calls, enables nested group transformations.
**Example:**
```python
# Source: Architecture patterns + coordinate handling
from dataclasses import dataclass, field
from typing import Optional, List, Union
from ..converters.coordinates import emu_to_pixels_float
from ..converters.colors import ColorValue

@dataclass
class RenderContext:
    """Context for rendering operations."""
    offset_x: float = 0.0  # Accumulated X offset (pixels)
    offset_y: float = 0.0  # Accumulated Y offset (pixels)
    warnings: List[str] = field(default_factory=list)

    # Default colors for unresolved references
    default_fill: str = "#333333"
    default_stroke: str = "#666666"
    default_text_color: str = "#FFFFFF"

    def to_pixels(self, emu: int) -> float:
        """Convert EMU to pixels."""
        return emu_to_pixels_float(emu)

    def to_position(self, emu_x: int, emu_y: int) -> tuple[float, float]:
        """Convert EMU coordinates to positioned pixels."""
        return (
            self.to_pixels(emu_x) + self.offset_x,
            self.to_pixels(emu_y) + self.offset_y
        )

    def child_context(self, group_x: int, group_y: int) -> 'RenderContext':
        """Create child context for nested group."""
        return RenderContext(
            offset_x=self.offset_x + self.to_pixels(group_x),
            offset_y=self.offset_y + self.to_pixels(group_y),
            warnings=self.warnings,  # Share warnings list
            default_fill=self.default_fill,
            default_stroke=self.default_stroke,
            default_text_color=self.default_text_color
        )

    def resolve_color(
        self,
        color: Optional[Union[ColorValue, str]],
        default: str = "none"
    ) -> str:
        """Resolve color to CSS value."""
        if color is None:
            return default
        if isinstance(color, ColorValue):
            return color.to_css_rgba()
        if isinstance(color, str):
            if color.startswith("GL.") or color.startswith("Gem."):
                # Unresolved reference - use default, log warning
                self.warnings.append(f"Unresolved color reference: {color}")
                return default
            return color
        return default
```

### Pattern 3: SVG Document Structure
**What:** Single SVG root with viewBox matching display dimensions, elements rendered in document order.
**When to use:** Top-level render for Display documents.
**Example:**
```python
# Source: MDN SVG documentation + svg.py API
import svg
from ..models.documents import Display

def render_display_to_svg(display: Display, ctx: RenderContext) -> svg.SVG:
    """Render Display to SVG element tree."""
    # Calculate viewport from display dimensions
    width = ctx.to_pixels(display.width)
    height = ctx.to_pixels(display.height)

    # Render all contained elements in order (z-order: first = bottom)
    elements = []
    for child in display.contained_elements:
        rendered = render_element(child, ctx)
        if rendered:
            elements.append(rendered)

    return svg.SVG(
        width=width,
        height=height,
        viewBox=svg.ViewBoxSpec(0, 0, width, height),
        elements=elements
    )
```

### Pattern 4: Inline HTML5 with Embedded SVG
**What:** Single self-contained HTML5 file with inline SVG and CSS, no external dependencies.
**When to use:** Final output generation.
**Example:**
```python
# Source: HTML5 best practices + industrial HMI conventions
HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }}</title>
    <style>
        :root {
            --bg-color: #1a1a2e;
            --text-color: #eaeaea;
            --accent-color: #16213e;
            --warning-color: #e94560;
        }
        body {
            margin: 0;
            padding: 20px;
            background-color: var(--bg-color);
            font-family: 'Segoe UI', 'Roboto', 'Arial', sans-serif;
            color: var(--text-color);
        }
        .display-container {
            background-color: var(--accent-color);
            border-radius: 4px;
            padding: 10px;
            display: inline-block;
        }
        svg {
            display: block;
        }
        .data-placeholder {
            font-family: 'Consolas', 'Monaco', monospace;
            fill: #00ff00;
        }
        .unresolved-element {
            fill: rgba(255, 0, 0, 0.1);
            stroke: #ff0000;
            stroke-dasharray: 5 5;
        }
    </style>
</head>
<body>
    <div class="display-container">
        {{ svg_content }}
    </div>
</body>
</html>
'''
```

### Pattern 5: Group Container Rendering
**What:** Groups create SVG `<g>` elements with transformed child context, preserving z-order.
**When to use:** Rendering Group elements with nested children.
**Example:**
```python
# Source: SVG rendering model + AHC structure analysis
@register_renderer("Group")
def render_group(group: 'Group', ctx: RenderContext) -> svg.Element:
    """Render Group with positioned children."""
    # Create child context with group offset
    child_ctx = ctx.child_context(group.x, group.y)

    # Render children in order (first = bottom of stack)
    children = []
    for child in group.children:
        rendered = render_element(child, child_ctx)
        if rendered:
            children.append(rendered)

    # Translate group position
    x, y = ctx.to_pixels(group.x), ctx.to_pixels(group.y)

    return svg.G(
        id=group.name,
        transform=[svg.Translate(x, y)],
        elements=children
    )
```

### Anti-Patterns to Avoid

- **String concatenation for SVG:** Use svg.py element constructors, not f-strings. Avoids XML escaping bugs and malformed output.
- **Global coordinate conversion:** Pass RenderContext through call chain, don't use global converter.
- **Hardcoded style values in renderers:** Use ctx.resolve_color() and style constants. Enables future theming.
- **Forgetting SVG namespace:** svg.py handles this automatically; don't manually build SVG strings.
- **Ignoring element order:** SVG renders in document order. Preserve AHC ContainedElements order for correct z-order.

## Don't Hand-Roll

Problems that look simple but have existing solutions:

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| SVG element generation | String concatenation | svg.py | Type safety, automatic escaping, validation |
| HTML templating | f-strings for full docs | Jinja2 | Cleaner structure, escaping, maintainable |
| SVG path commands | Manual M/L/C construction | svg.py Path methods | Edge cases in number formatting, separators |
| Color parsing | Regex for hex | Phase 1 ColorValue | Already built, tested, handles ARGB correctly |
| Coordinate conversion | Ad-hoc division | Phase 1 emu_to_pixels | Consistency, precision handling |

**Key insight:** Phase 1 already provides coordinate and color conversion. Phase 2 should use those, not rebuild them. Focus on SVG generation and HTML assembly.

## Common Pitfalls

### Pitfall 1: SVG Namespace Issues with Inline Embedding
**What goes wrong:** Inline SVG in HTML doesn't render if namespace is missing or malformed.
**Why it happens:** SVG elements must be in `http://www.w3.org/2000/svg` namespace.
**How to avoid:**
1. svg.py automatically includes correct namespace
2. When embedding in HTML, ensure no duplicate xmlns attributes
3. Test output in browser developer tools (check for "unknown element" warnings)
**Warning signs:** Elements visible in DOM but not rendering, works in some browsers not others.

### Pitfall 2: Text Positioning and Baseline Alignment
**What goes wrong:** Text appears offset from expected position, especially vertically.
**Why it happens:** SVG text positioning is based on baseline, not bounding box. Different dominant-baseline values shift text.
**How to avoid:**
1. Use `dominant_baseline="middle"` for vertically centered text
2. Use `text_anchor="middle"` for horizontally centered text
3. For top-left positioning, adjust Y by approximate font ascent
**Warning signs:** Text touching element borders, text offset from labeled position.

### Pitfall 3: Freeform Path Coordinate System
**What goes wrong:** Freeform paths render in wrong position or wrong size.
**Why it happens:** AHC segment points are relative to element's X/Y, not absolute. Path d attribute needs correct origin handling.
**How to avoid:**
1. Start path with `M` command at first segment point
2. Add element X/Y offset to all segment points OR use transform on container
3. Close path with `Z` if is_closed is True
**Warning signs:** Paths floating in wrong location, paths too large/small.

### Pitfall 4: DataLink Placeholder Visibility
**What goes wrong:** Data-bound elements are invisible or show "None" literally.
**Why it happens:** DataLink has no label, only data_source expression. Without OPC, value is unknown.
**How to avoid:**
1. Render DataLink as text element with styled placeholder
2. Use data type to format placeholder (numeric: "---", string: "[Data]")
3. Apply distinct visual style (monospace font, green color like HMI terminals)
**Warning signs:** Blank spots where data values should be, "None" text appearing.

### Pitfall 5: Line Thickness Reference Resolution
**What goes wrong:** Lines render with wrong stroke width or no stroke.
**Why it happens:** line_thickness can be int (EMU), str (reference like "GL.Library.S_LightLine"), or None.
**How to avoid:**
1. Check type before conversion
2. For references, use default thickness (1-2 pixels) and log warning
3. For EMU values, convert to pixels
4. For None, use sensible default (1 pixel)
**Warning signs:** All lines same thickness, very thick lines, invisible lines.

## Code Examples

### Example 1: Rendering Rectangle
```python
# Source: svg.py documentation + Phase 1 model analysis
import svg
from ..models.elements import Rectangle

@register_renderer("Rectangle")
def render_rectangle(rect: Rectangle, ctx: RenderContext) -> svg.Element:
    """Render Rectangle to SVG rect element."""
    x, y = ctx.to_position(rect.x, rect.y)
    w = ctx.to_pixels(rect.width)
    h = ctx.to_pixels(rect.height)

    fill = ctx.resolve_color(rect.fill_color, default="none")
    stroke = ctx.resolve_color(rect.line_color, default="none")

    # Handle line thickness (int EMU, str reference, or None)
    stroke_width = 1.0
    if rect.line_thickness is not None:
        if isinstance(rect.line_thickness, int):
            stroke_width = ctx.to_pixels(rect.line_thickness)
        else:
            ctx.warnings.append(f"Unresolved line thickness: {rect.line_thickness}")
            stroke_width = 1.0

    return svg.Rect(
        x=x, y=y, width=w, height=h,
        fill=fill, stroke=stroke, stroke_width=stroke_width,
        id=rect.name
    )
```

### Example 2: Rendering Freeform Path
```python
# Source: MDN SVG paths + AHC segment analysis
import svg
from ..models.elements import Freeform

@register_renderer("Freeform")
def render_freeform(ff: Freeform, ctx: RenderContext) -> svg.Element:
    """Render Freeform to SVG path element."""
    if not ff.segment_points:
        return svg.G()  # Empty group for no points

    # Build path data from segment points
    # Points are in EMU relative to element position
    path_commands = []

    for i, (px, py) in enumerate(ff.segment_points):
        x = ctx.to_pixels(px)
        y = ctx.to_pixels(py)
        if i == 0:
            path_commands.append(svg.MoveTo(x, y))
        else:
            path_commands.append(svg.LineTo(x, y))

    if ff.is_closed:
        path_commands.append(svg.ClosePath())

    fill = ctx.resolve_color(ff.fill_color, default="none")
    stroke = ctx.resolve_color(ff.line_color, default="none")
    stroke_width = 1.0
    if ff.line_thickness and isinstance(ff.line_thickness, int):
        stroke_width = ctx.to_pixels(ff.line_thickness)

    # Position at element X/Y
    x, y = ctx.to_position(ff.x, ff.y)

    return svg.Path(
        d=path_commands,
        fill=fill, stroke=stroke, stroke_width=stroke_width,
        transform=[svg.Translate(x, y)],
        id=ff.name
    )
```

### Example 3: Rendering Text
```python
# Source: SVG text documentation + AHC Text model
import svg
from ..models.elements import Text

@register_renderer("Text")
def render_text(text: Text, ctx: RenderContext) -> svg.Element:
    """Render Text to SVG text element."""
    x, y = ctx.to_position(text.x, text.y)
    w = ctx.to_pixels(text.width)
    h = ctx.to_pixels(text.height)

    color = ctx.resolve_color(text.foreground, default=ctx.default_text_color)

    # Map alignment to SVG text-anchor
    anchor_map = {"Left": "start", "Center": "middle", "Right": "end"}
    text_anchor = anchor_map.get(text.horizontal_alignment, "start")

    # Adjust X for text-anchor
    if text_anchor == "middle":
        x += w / 2
    elif text_anchor == "end":
        x += w

    # Vertical centering (approximate)
    y += h / 2

    # Default font settings (references not resolved in Phase 2)
    font_family = "'Segoe UI', 'Roboto', Arial, sans-serif"
    font_size = 14  # Default size in pixels

    return svg.Text(
        x=x, y=y,
        text=text.label or "",
        fill=color,
        font_family=font_family,
        font_size=font_size,
        text_anchor=text_anchor,
        dominant_baseline="middle",
        id=text.name
    )
```

### Example 4: Rendering DataLink Placeholder
```python
# Source: HMI conventions + AHC DataLink model
import svg
from ..models.elements import DataLink

@register_renderer("DataLink")
def render_datalink(dl: DataLink, ctx: RenderContext) -> svg.Element:
    """Render DataLink as placeholder text."""
    x, y = ctx.to_position(dl.x, dl.y)
    w = ctx.to_pixels(dl.width)
    h = ctx.to_pixels(dl.height)

    color = ctx.resolve_color(dl.foreground, default="#00FF00")  # HMI green

    # Map alignment
    anchor_map = {"Left": "start", "Center": "middle", "Right": "end"}
    text_anchor = anchor_map.get(dl.horizontal_alignment, "start")

    if text_anchor == "middle":
        x += w / 2
    elif text_anchor == "end":
        x += w

    y += h / 2

    # Placeholder based on data type
    placeholder = "---"
    if dl.data_link_type == "String":
        placeholder = "[Data]"
    elif dl.data_link_type == "ScaledNumeric":
        placeholder = "0.00" if dl.decimal_places else "0"

    return svg.Text(
        x=x, y=y,
        text=placeholder,
        fill=color,
        font_family="'Consolas', 'Monaco', monospace",
        font_size=14,
        text_anchor=text_anchor,
        dominant_baseline="middle",
        class_=["data-placeholder"],
        id=dl.name
    )
```

### Example 5: HTML Output Generation
```python
# Source: HTML5 best practices
from jinja2 import Template
import svg

HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }}</title>
    <style>
        :root {
            --bg-color: #1a1a2e;
            --text-color: #eaeaea;
        }
        * { box-sizing: border-box; }
        body {
            margin: 0;
            padding: 20px;
            background: var(--bg-color);
            font-family: 'Segoe UI', Roboto, sans-serif;
        }
        .display-container {
            background: #16213e;
            border-radius: 8px;
            padding: 16px;
            display: inline-block;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        }
        .display-title {
            color: var(--text-color);
            font-size: 18px;
            margin-bottom: 12px;
            font-weight: 600;
        }
        svg { display: block; }
        .data-placeholder {
            font-family: 'Consolas', monospace;
        }
    </style>
</head>
<body>
    <div class="display-container">
        <div class="display-title">{{ title }}</div>
        {{ svg_content }}
    </div>
</body>
</html>
'''

def generate_html(
    title: str,
    svg_element: svg.SVG,
    output_path: str
) -> None:
    """Generate self-contained HTML5 file with embedded SVG."""
    template = Template(HTML_TEMPLATE)
    svg_content = str(svg_element)  # svg.py renders to string

    html = template.render(
        title=title,
        svg_content=svg_content
    )

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| svgwrite | svg.py or drawsvg | 2024 | svgwrite unmaintained since 2022 |
| External CSS files | Inline styles + CSS custom properties | HTML5 standard | Self-contained output, no external deps |
| xmlns on every element | Single xmlns on root SVG | Always standard | Cleaner output, svg.py handles automatically |
| Custom XML building | Typed SVG library | 2024+ | Type safety, validation, less error-prone |

**Deprecated/outdated:**
- **svgwrite**: Unmaintained since 2022. Use svg.py (type-safe, active) or drawsvg (more features).
- **XML string concatenation**: Error-prone. Use library that builds proper element trees.

## Open Questions

1. **Triangle Rendering**
   - What we know: Triangle element exists with bounding box (x, y, width, height)
   - What's unclear: How to determine which direction triangle points (up, down, left, right)
   - Recommendation: Default to upward-pointing triangle (vertices at top-center, bottom-left, bottom-right). May need to investigate sample files for additional properties.

2. **Font Resolution**
   - What we know: Font references like `GL.Library.S_InfoTextFont` exist
   - What's unclear: How to resolve these without database access (Phase 3)
   - Recommendation: Use sensible defaults in Phase 2. Build font mapping table. Log unresolved references.

3. **Line X2/Y2 vs SegmentPoints**
   - What we know: Lines can have X2/Y2 properties AND/OR SegmentCollection
   - What's unclear: Priority when both present, coordinate interpretation
   - Recommendation: Prefer segment_points if present, fall back to x+x2, y+y2 endpoints.

## Sources

### Primary (HIGH confidence)
- [svg.py GitHub](https://github.com/orsinium-labs/svg.py) - Library documentation, API reference
- [MDN SVG Paths](https://developer.mozilla.org/en-US/docs/Web/SVG/Tutorials/SVG_from_scratch/Paths) - Path command reference
- [MDN SVG Text](https://developer.mozilla.org/en-US/docs/Web/SVG/Element/text) - Text positioning
- [W3C SVG Rendering Model](https://www.w3.org/TR/2015/WD-SVG2-20150915/render.html) - Z-order specification
- [MDN SVG in HTML](https://developer.mozilla.org/en-US/docs/Web/SVG/Guides/SVG_in_HTML) - Inline embedding

### Secondary (MEDIUM confidence)
- [Industrial HMI Design Best Practices](https://www.dataparc.com/blog/hmi-design-best-practices-complete-guide/) - Visual conventions
- [CSS-Tricks SVG Text](https://css-tricks.com/svg-text-typographic-designs/) - Text rendering patterns
- [Vecta.io Fonts in SVG](https://vecta.io/blog/using-fonts-in-svg) - Font handling
- Phase 1 codebase analysis - Existing data model structure

### Tertiary (LOW confidence)
- [drawsvg PyPI](https://pypi.org/project/drawsvg/) - Alternative library reference
- [HMI Design Guide](https://www.eleken.co/blog-posts/human-machine-interface-design) - General HMI principles

## Recommendations for Claude's Discretion Items

Based on research findings, here are recommendations for the areas delegated to Claude's discretion in CONTEXT.md:

### Visual Fidelity
**Recommendation:** Functional approximation, not pixel-perfect DeltaV match.
- Use professional industrial styling (dark background, clean lines, clear hierarchy)
- Prioritize clarity and readability over exact DeltaV appearance
- Accept minor differences in font rendering and exact spacing
- Ensure elements are recognizable and convey process information correctly

### HTML Output Structure
**Recommendation:** Single self-contained HTML5 file with inline SVG and CSS.
- No external dependencies (fonts, stylesheets, scripts)
- CSS custom properties for theming flexibility
- Responsive container but fixed SVG dimensions matching display
- Clean, readable HTML for debugging

### Data Placeholder Display
**Recommendation:** Styled placeholder values based on data type.
- ScaledNumeric: "0.00" or "---" with decimal places from configuration
- String: "[Data]" in brackets
- Visual styling: Monospace font, HMI green (#00FF00), distinct from static text
- Preserve DataLink name as element ID for future OPC binding

### Missing/Unknown Elements
**Recommendation:** Graceful degradation with visual indication.
- UnknownElement: Render as dashed-outline rectangle with element name
- Missing colors/styles: Use sensible defaults, log warning
- Empty Groups: Render as invisible container (no placeholder needed)
- Never fail the entire render for a single element issue

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - svg.py verified current (Dec 2025 release), pure Python, type-safe
- Architecture: HIGH - Follows established patterns from Phase 1, renderer registry mirrors parser
- Pitfalls: HIGH - Cross-verified with MDN documentation and domain pitfalls research

**Research date:** 2026-02-04
**Valid until:** 2026-03-04 (stable domain, SVG spec doesn't change)
