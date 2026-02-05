# Phase 1: Foundation - Research

**Researched:** 2026-02-04
**Domain:** XML parsing, coordinate conversion, color conversion for AHC files
**Confidence:** HIGH

## Summary

Phase 1 establishes the parsing infrastructure for converting AHC XML files into a structured data model. This includes parsing all four file types (Display, GemClass, SharedValue/StandardValue, ControlDisplay/ContextualDisplay), implementing EMU-to-pixel coordinate conversion, and handling ARGB-to-web color conversion.

The research confirms:
- **lxml** is the correct XML parsing library (10-25x faster than stdlib, XPath support, parent navigation)
- **Python dataclasses** are ideal for the tree-structured data model (zero dependencies, type hints, immutable optional)
- EMU conversion is straightforward: `pixels = EMU / 9525` at 96 DPI (preserve as integers internally, convert on output)
- ARGB color format (`#AARRGGBB`) requires reordering for web CSS (`rgba(R, G, B, A/255)`)
- Lenient parsing with warning collection is the right approach for production AHC files

**Primary recommendation:** Use lxml.etree.fromstring() for parsing, dataclasses for element types, preserve EMU internally, convert to pixels only at output boundaries.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| **lxml** | 6.0.2 | XML parsing | 10-25x faster than stdlib, XPath 1.0, parent/sibling navigation, well-tested |
| **dataclasses** | stdlib | Data model | Zero deps, type hints, immutable-capable, clean syntax |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| **defusedxml** | 0.7.1 | Security wrapper | Only if processing untrusted AHC files (not needed for internal DeltaV exports) |
| **typing** | stdlib | Type annotations | All interfaces and function signatures |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| lxml | xml.etree.ElementTree | No parent navigation, no XPath, slower - not recommended |
| dataclasses | Pydantic | Runtime validation overhead not needed for internal data model |
| dataclasses | TypedDict | Less structure, no methods, harder to maintain |

**Installation:**
```bash
pip install lxml==6.0.2
```

## Architecture Patterns

### Recommended Project Structure
```
src/
  ahc_parser/
    __init__.py           # Public API
    models/
      __init__.py
      base.py             # BaseElement, common interfaces
      elements.py         # Rectangle, Line, Text, Freeform, etc.
      containers.py       # Group, Gem (reference only)
      documents.py        # Display, GemClass, StandardValue, etc.
    parser/
      __init__.py
      xml_parser.py       # Main parsing logic
      element_handlers.py # Type-specific parsing
      property_parser.py  # Property extraction (Value/Reference patterns)
    converters/
      __init__.py
      coordinates.py      # EMU to pixels
      colors.py           # ARGB to web RGBA
    errors.py             # Warning collection types
```

### Pattern 1: Discriminated Union with Base Interface

**What:** Common base interface for all elements with type discriminator, extended by type-specific interfaces.

**When to use:** All parsed elements in the data model.

**Example:**
```python
# Source: Phase context decisions + dataclass best practices
from dataclasses import dataclass, field
from typing import Optional, Union, Literal
from abc import ABC

@dataclass
class BaseElement(ABC):
    """Common properties for all AHC elements."""
    name: str
    element_type: str  # Discriminator
    x: int = 0         # EMU (preserved as integer)
    y: int = 0         # EMU
    width: int = 0     # EMU
    height: int = 0    # EMU

@dataclass
class Rectangle(BaseElement):
    """Rectangle element with fill and stroke."""
    element_type: Literal["Rectangle"] = field(default="Rectangle", init=False)
    fill_color: Optional[Union[str, 'ColorValue']] = None  # Resolved or reference string
    line_color: Optional[Union[str, 'ColorValue']] = None
    line_thickness: Optional[Union[int, str]] = None  # EMU or reference string

@dataclass
class Line(BaseElement):
    """Line element with endpoints."""
    element_type: Literal["Line"] = field(default="Line", init=False)
    x1: int = 0  # Alternative: X2 in AHC
    y1: int = 0  # Alternative: Y2 in AHC (often 0 for horizontal lines)
    x2: int = 0
    y2: int = 0
    line_color: Optional[Union[str, 'ColorValue']] = None
    line_thickness: Optional[Union[int, str]] = None

@dataclass
class Text(BaseElement):
    """Text element with font and alignment."""
    element_type: Literal["Text"] = field(default="Text", init=False)
    label: Optional[str] = None  # Can be value or reference
    font: Optional[Union[str, 'FontValue']] = None
    foreground: Optional[Union[str, 'ColorValue']] = None
    horizontal_alignment: str = "Left"  # Left, Center, Right
    text_wrapping: bool = False
```

### Pattern 2: Value/Reference Union Type

**What:** Properties can be either concrete values or reference strings (like `GL.Library.S_VesselColor`).

**When to use:** All color, font, and style properties in AHC.

**Example:**
```python
# Source: Sample file analysis
from dataclasses import dataclass
from typing import Union

@dataclass
class ColorValue:
    """Resolved ARGB color value."""
    a: int  # 0-255
    r: int
    g: int
    b: int

    def to_css_rgba(self) -> str:
        """Convert to CSS rgba() format."""
        return f"rgba({self.r}, {self.g}, {self.b}, {self.a/255:.3f})"

    def to_css_hex(self) -> str:
        """Convert to CSS #RRGGBBAA format."""
        return f"#{self.r:02x}{self.g:02x}{self.b:02x}{self.a:02x}"

# Property type: either resolved or reference string
ColorProperty = Union[ColorValue, str]  # str = "GL.Library.S_VesselColor"
```

### Pattern 3: Warning Collector

**What:** Collect warnings during parsing instead of failing on non-critical issues.

**When to use:** Unknown elements, missing optional properties, version mismatches.

**Example:**
```python
# Source: Phase context decisions
from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum

class WarningSeverity(Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"

@dataclass
class ParseWarning:
    file_path: str
    line_number: Optional[int]
    message: str
    severity: WarningSeverity = WarningSeverity.WARNING
    element_name: Optional[str] = None

@dataclass
class ParseResult:
    document: 'Document'  # Parsed result
    warnings: List[ParseWarning] = field(default_factory=list)
    schema_version: Optional[str] = None

    @property
    def has_errors(self) -> bool:
        return any(w.severity == WarningSeverity.ERROR for w in self.warnings)
```

### Pattern 4: Registry for Element Handlers

**What:** Map element tag names to handler functions/classes.

**When to use:** Dispatching parsing logic by element type.

**Example:**
```python
# Source: ARCHITECTURE.md recommendations
from typing import Dict, Callable, Any
from lxml import etree

ElementHandler = Callable[[etree._Element], 'BaseElement']
_handlers: Dict[str, ElementHandler] = {}

def register_handler(tag_name: str):
    """Decorator to register element handlers."""
    def decorator(handler: ElementHandler) -> ElementHandler:
        _handlers[tag_name] = handler
        return handler
    return decorator

@register_handler("Rectangle")
def parse_rectangle(elem: etree._Element) -> Rectangle:
    return Rectangle(
        name=elem.get("Name", ""),
        x=_get_int_value(elem, "X", 0),
        y=_get_int_value(elem, "Y", 0),
        width=_get_int_value(elem, "Width", 0),
        height=_get_int_value(elem, "Height", 0),
        fill_color=_get_color_property(elem, "FillColor"),
        line_color=_get_color_property(elem, "LineColor"),
        line_thickness=_get_property(elem, "LineThickness"),
    )

def parse_element(elem: etree._Element) -> BaseElement:
    """Parse any element using registered handler."""
    handler = _handlers.get(elem.tag)
    if handler:
        return handler(elem)
    return parse_unknown(elem)  # Fallback for unknown types
```

### Anti-Patterns to Avoid

- **Giant if/elif chains for element types:** Use registry pattern instead
- **Parsing and conversion in same function:** Separate parsing (XML->model) from conversion (EMU->pixels)
- **Throwing exceptions on unknown elements:** Collect warnings, preserve raw data
- **Direct string manipulation for colors:** Use ColorValue class with conversion methods
- **Mixing EMU and pixel values:** Keep all coordinates in EMU until render time

## Don't Hand-Roll

Problems that look simple but have existing solutions:

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| XML parsing | String regex/split | lxml.etree | Edge cases (namespaces, encoding, entities) |
| ARGB parsing | Manual hex slicing | Structured function with tests | Off-by-one errors, format variations |
| Tree traversal | Recursive functions | lxml iterators + explicit stack | Stack overflow on deep trees |
| Property extraction | elem.find() chains | Helper functions with null safety | DRY, consistent error handling |

**Key insight:** AHC XML has consistent patterns (`<Property><Value>...</Value></Property>` or `<Property><Reference>...</Reference></Property>`). Build property extraction helpers once and reuse everywhere.

## Common Pitfalls

### Pitfall 1: ARGB vs RGBA Color Order

**What goes wrong:** AHC uses `#AARRGGBB` (alpha first), CSS uses `#RRGGBBAA` or `rgba(r,g,b,a)`. Direct usage produces completely wrong colors.

**Why it happens:** Both are 8-character hex strings. Alpha=FF (opaque) in ARGB position becomes red=FF in RGBA interpretation.

**How to avoid:**
1. Parse ARGB into separate components immediately
2. Never pass raw hex strings to CSS
3. Unit test with known colors: `#FF0000FF` (opaque blue) should produce `rgba(0, 0, 255, 1.0)`

**Warning signs:** Colors wildly wrong, transparency issues, red/blue swapped.

### Pitfall 2: EMU Precision Loss

**What goes wrong:** Floating point errors accumulate across complex drawings, causing 1-2 pixel misalignment.

**Why it happens:** Naive `EMU / 9525.0` division introduces floating point errors.

**How to avoid:**
1. Store all coordinates as integers in EMU
2. Only convert to pixels at final render step
3. Use consistent rounding: `round(emu / 9525)` not `int(emu / 9525)`
4. Apply conversion at leaf elements, not containers

**Warning signs:** Pipes don't connect, text overlaps borders, elements don't align.

### Pitfall 3: Nested Property Wrappers

**What goes wrong:** Properties have inconsistent wrapping depth. FillColor can be:
- `<FillColor><Value>#FF0000</Value></FillColor>` (simple)
- `<FillColor><Value><SolidColorBrush><Color>#FF0000</Color></SolidColorBrush></Value></FillColor>` (nested)
- `<FillColor><Reference>GL.Library.S_VesselColor</Reference></FillColor>` (reference)

**Why it happens:** AHC format evolved over time, supports multiple representation styles.

**How to avoid:**
1. Property extraction must check for both `<Value>` and `<Reference>` children
2. For Value, check if content is direct text or nested elements
3. Build extraction helpers that handle all cases

**Warning signs:** Colors not extracted, "None" where values should be.

### Pitfall 4: Missing Required Properties

**What goes wrong:** Element is missing Name attribute, parser fails.

**Why it happens:** Malformed or hand-edited AHC files.

**How to avoid:**
1. Use default/placeholder for missing required properties
2. Generate warning but don't fail
3. Name placeholder: `"Unnamed_{element_type}_{index}"`

**Warning signs:** Parser crashes on specific files, empty element lists.

### Pitfall 5: Children vs ContainedElements

**What goes wrong:** Groups use `<Children>`, root documents use `<ContainedElements>`. Parsing only one misses elements.

**Why it happens:** Different XML structure at different levels.

**How to avoid:**
1. Document parsing checks both tag names
2. Group parsing specifically looks for `<Children>`
3. Recursive parsing handles both cases

**Warning signs:** Groups render empty, elements missing.

## Code Examples

### Example 1: Parsing XML Document

```python
# Source: lxml documentation + sample file analysis
from lxml import etree
from typing import Optional
from dataclasses import dataclass, field
from pathlib import Path

def parse_ahc_file(file_path: Path) -> ParseResult:
    """Parse an AHC file into structured data model."""
    warnings = []

    try:
        tree = etree.parse(str(file_path))
        root = tree.getroot()
    except etree.XMLSyntaxError as e:
        # Malformed XML is fatal
        raise ParseError(f"Malformed XML: {e}") from e

    # Determine document type from root tag
    doc_type = root.tag  # Display, GemClass, StandardValue, ContextualDisplay, LayoutTemplate
    schema_version = root.get("SchemaVersion")

    # Warn if unexpected version
    if schema_version and not schema_version.startswith("14.3."):
        warnings.append(ParseWarning(
            file_path=str(file_path),
            line_number=1,
            message=f"Unexpected schema version: {schema_version} (tested with 14.3.x)",
            severity=WarningSeverity.WARNING
        ))

    # Parse document based on type
    document = parse_document(root, doc_type, warnings)

    return ParseResult(
        document=document,
        warnings=warnings,
        schema_version=schema_version
    )
```

### Example 2: Property Extraction Helpers

```python
# Source: Sample file analysis
from lxml import etree
from typing import Optional, Union

def get_property_value(elem: etree._Element, prop_name: str) -> Optional[Union[str, etree._Element]]:
    """
    Extract property value, handling Value/Reference patterns.

    Returns:
        - String for Reference (e.g., "GL.Library.S_VesselColor")
        - String for simple Value (e.g., "Center")
        - Element for complex Value (e.g., SolidColorBrush)
        - None if property doesn't exist
    """
    prop = elem.find(prop_name)
    if prop is None:
        return None

    # Check for Reference first
    ref = prop.find("Reference")
    if ref is not None and ref.text:
        return ref.text.strip()

    # Check for Value
    value = prop.find("Value")
    if value is None:
        return None

    # Value might have child elements (SolidColorBrush, Font, etc.)
    if len(value) > 0:
        return value[0]  # Return the child element

    # Simple text value
    return value.text.strip() if value.text else None

def get_int_property(elem: etree._Element, prop_name: str, default: int = 0) -> int:
    """Extract integer property value (for coordinates, dimensions)."""
    value = get_property_value(elem, prop_name)
    if value is None:
        return default
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return default
    return default
```

### Example 3: Color Parsing

```python
# Source: Phase context + pitfall research
import re
from dataclasses import dataclass
from typing import Optional, Union

@dataclass
class ColorValue:
    """Parsed ARGB color."""
    a: int
    r: int
    g: int
    b: int

    def to_css_rgba(self) -> str:
        alpha = round(self.a / 255, 3)
        return f"rgba({self.r}, {self.g}, {self.b}, {alpha})"

def parse_color(color_str: str) -> Optional[ColorValue]:
    """
    Parse ARGB hex color string.

    Handles formats:
    - #AARRGGBB (8 chars, standard)
    - #RRGGBB (6 chars, assume FF alpha)
    - AARRGGBB (no hash)
    """
    color_str = color_str.strip()
    if color_str.startswith('#'):
        color_str = color_str[1:]

    if len(color_str) == 8:
        # AARRGGBB format
        a = int(color_str[0:2], 16)
        r = int(color_str[2:4], 16)
        g = int(color_str[4:6], 16)
        b = int(color_str[6:8], 16)
        return ColorValue(a=a, r=r, g=g, b=b)

    elif len(color_str) == 6:
        # RRGGBB format (assume opaque)
        r = int(color_str[0:2], 16)
        g = int(color_str[2:4], 16)
        b = int(color_str[4:6], 16)
        return ColorValue(a=255, r=r, g=g, b=b)

    return None  # Unparseable

def parse_color_property(prop_value: Union[str, etree._Element, None]) -> Optional[Union[ColorValue, str]]:
    """
    Parse color from property value.

    Returns:
        - ColorValue if resolved
        - str if reference (e.g., "GL.Library.S_VesselColor")
        - None if not present
    """
    if prop_value is None:
        return None

    if isinstance(prop_value, str):
        # Could be reference or hex color
        if prop_value.startswith("GL.") or prop_value.startswith("Gem."):
            return prop_value  # Reference string
        return parse_color(prop_value)

    # Element: look for SolidColorBrush/Color
    if prop_value.tag == "SolidColorBrush":
        color_elem = prop_value.find("Color")
        if color_elem is not None and color_elem.text:
            return parse_color(color_elem.text)

    return None
```

### Example 4: Coordinate Conversion

```python
# Source: openpyxl units + EMU research
from dataclasses import dataclass

# EMU constants
EMU_PER_INCH = 914400
DEFAULT_DPI = 96
EMU_PER_PIXEL = EMU_PER_INCH // DEFAULT_DPI  # 9525

@dataclass
class CoordinateConverter:
    """Convert EMU coordinates to pixels."""
    dpi: int = 96

    @property
    def emu_per_pixel(self) -> int:
        return EMU_PER_INCH // self.dpi

    def to_pixels(self, emu: int) -> int:
        """Convert EMU to pixels, rounding to nearest integer."""
        return round(emu / self.emu_per_pixel)

    def to_pixels_float(self, emu: int) -> float:
        """Convert EMU to pixels as float (for SVG precision)."""
        return emu / self.emu_per_pixel

# Default converter for 96 DPI
default_converter = CoordinateConverter()

def emu_to_pixels(emu: int) -> int:
    """Convenience function: EMU to pixels at 96 DPI."""
    return round(emu / EMU_PER_PIXEL)
```

### Example 5: Parsing ContainedElements

```python
# Source: Sample file analysis
from lxml import etree
from typing import List

def parse_contained_elements(
    container: etree._Element,
    warnings: List[ParseWarning],
    file_path: str
) -> List[BaseElement]:
    """
    Parse ContainedElements or Children into element list.
    Preserves order for z-ordering.
    """
    elements = []

    # Check both possible container names
    contained = container.find("ContainedElements")
    if contained is None:
        contained = container.find("Children")
    if contained is None:
        return elements

    for child in contained:
        tag = child.tag
        handler = _handlers.get(tag)

        if handler:
            try:
                element = handler(child)
                elements.append(element)
            except Exception as e:
                warnings.append(ParseWarning(
                    file_path=file_path,
                    line_number=child.sourceline,
                    message=f"Error parsing {tag}: {e}",
                    severity=WarningSeverity.ERROR,
                    element_name=child.get("Name")
                ))
        else:
            # Unknown element type
            element = parse_unknown(child)
            elements.append(element)
            warnings.append(ParseWarning(
                file_path=file_path,
                line_number=child.sourceline,
                message=f"Unknown element type: {tag}",
                severity=WarningSeverity.WARNING,
                element_name=child.get("Name")
            ))

    return elements
```

### Example 6: Segment Point Parsing (for Freeform/Line)

```python
# Source: Sample file analysis (REACTOR_VESSEL4.gc.ahc)
from typing import List, Tuple

def parse_segment_points(segment_collection: etree._Element) -> List[Tuple[int, int]]:
    """
    Parse SegmentCollection into list of (x, y) coordinate pairs.

    Structure:
    <SegmentCollection>
      <Value>
        <SegmentRangedCollection>
          <LineSegment>
            <SegmentPoint>x, y</SegmentPoint>
          </LineSegment>
          ...
        </SegmentRangedCollection>
      </Value>
    </SegmentCollection>
    """
    points = []

    value = segment_collection.find("Value")
    if value is None:
        return points

    ranged = value.find("SegmentRangedCollection")
    if ranged is None:
        return points

    for segment in ranged:
        point_elem = segment.find("SegmentPoint")
        if point_elem is not None and point_elem.text:
            # Format: "x, y" (EMU values)
            coords = point_elem.text.split(",")
            if len(coords) == 2:
                try:
                    x = int(coords[0].strip())
                    y = int(coords[1].strip())
                    points.append((x, y))
                except ValueError:
                    pass  # Skip malformed points

    return points
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| xml.dom.minidom | lxml.etree | 2008+ | 10-25x performance improvement |
| Dict-based models | dataclasses | Python 3.7+ (2018) | Type safety, IDE support, cleaner code |
| Global variables | Dependency injection | Modern Python | Testability, isolation |

**Deprecated/outdated:**
- **xml.dom.minidom**: Slow, memory-hungry. Use lxml.etree.
- **svgwrite** (mentioned in STACK.md): Unmaintained since 2022. Use drawsvg for Phase 2.

## Open Questions

1. **Font Value Structure**
   - What we know: Font references like `GL.Library.S_InfoTextFont` exist
   - What's unclear: Exact structure of inline font definitions in AHC
   - Recommendation: Parse sample files, document structure when encountered. Default handling in Phase 1, full resolution in Phase 3.

2. **Animation/Visibility Properties**
   - What we know: Elements have `<Visibility><Animation>...</Animation></Visibility>` with MethodUsageAnimation
   - What's unclear: Whether to parse animation details in Phase 1 or Phase 2
   - Recommendation: Parse animation presence as boolean in Phase 1 (has_animation: bool), defer method resolution.

## Sources

### Primary (HIGH confidence)
- [lxml Tutorial](https://lxml.de/tutorial.html) - Parsing patterns, element access
- [lxml Performance](https://lxml.de/performance.html) - Why lxml over stdlib
- [openpyxl Units](https://openpyxl.readthedocs.io/en/stable/_modules/openpyxl/utils/units.html) - EMU conversion formulas
- [EMU in OOXML](https://startbigthinksmall.wordpress.com/2010/01/04/points-inches-and-emus-measuring-units-in-office-open-xml/) - EMU constants and rationale
- Python dataclasses documentation - Data model patterns

### Secondary (MEDIUM confidence)
- Sample AHC files analysis (small_test.ahc, REACTOR_VESSEL4.gc.ahc, etc.) - XML structure patterns
- [RGBA color model](https://en.wikipedia.org/wiki/RGBA_color_model) - Color format differences
- [Color Converter](https://www.myfixguide.com/color-converter/) - ARGB vs RGBA format

### Tertiary (LOW confidence)
- General Python best practices for large-scale parsing

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - lxml and dataclasses are well-established, verified in prior project research
- Architecture: HIGH - Patterns from ARCHITECTURE.md align with compiler design principles
- Pitfalls: HIGH - Verified against sample files and documented in PITFALLS.md

**Research date:** 2026-02-04
**Valid until:** 2026-03-04 (stable domain, patterns won't change)
