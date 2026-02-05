"""
Primitive element models for AHC graphics.

Each element extends BaseElement with type-specific properties.
Colors and fonts can be either resolved values or reference strings.
"""

from dataclasses import dataclass, field
from typing import Optional, Union, List, Tuple, Literal

from .base import BaseElement
from ..converters.colors import ColorValue

# Type aliases for properties that can be values or references
ColorProperty = Optional[Union[ColorValue, str]]  # ColorValue or "GL.Library.S_*"
ThicknessProperty = Optional[Union[int, str]]     # EMU int or reference string
FontProperty = Optional[Union['FontValue', str]]  # FontValue or reference string


@dataclass
class FontValue:
    """Parsed font definition."""
    family: str = "Arial"
    size: int = 95250  # EMU, roughly 10pt
    bold: bool = False
    italic: bool = False


@dataclass
class Rectangle(BaseElement):
    """Rectangle element with fill and stroke."""
    element_type: Literal["Rectangle"] = field(default="Rectangle", init=False)
    fill_color: ColorProperty = None
    line_color: ColorProperty = None
    line_thickness: ThicknessProperty = None


@dataclass
class RoundedRectangle(BaseElement):
    """Rounded rectangle with corner radius."""
    element_type: Literal["RoundedRectangle"] = field(default="RoundedRectangle", init=False)
    fill_color: ColorProperty = None
    line_color: ColorProperty = None
    line_thickness: ThicknessProperty = None
    corner_radius_x: int = 0  # EMU
    corner_radius_y: int = 0  # EMU


@dataclass
class Line(BaseElement):
    """
    Line element.

    Lines can be defined two ways in AHC:
    1. X2/Y2 properties (relative to X/Y)
    2. SegmentCollection with coordinate pairs

    We store segment_points for flexibility.
    """
    element_type: Literal["Line"] = field(default="Line", init=False)
    x2: int = 0  # EMU, X offset of endpoint
    y2: int = 0  # EMU, Y offset of endpoint
    line_color: ColorProperty = None
    line_thickness: ThicknessProperty = None
    segment_points: List[Tuple[int, int]] = field(default_factory=list)


@dataclass
class Triangle(BaseElement):
    """Triangle element."""
    element_type: Literal["Triangle"] = field(default="Triangle", init=False)
    fill_color: ColorProperty = None
    line_color: ColorProperty = None
    line_thickness: ThicknessProperty = None
    # Triangle points derived from bounding box and type


@dataclass
class Freeform(BaseElement):
    """
    Freeform path element (arbitrary polygon/polyline).

    segment_points contains list of (x, y) coordinates in EMU.
    is_closed determines if path should be closed (polygon vs polyline).
    """
    element_type: Literal["Freeform"] = field(default="Freeform", init=False)
    fill_color: ColorProperty = None
    line_color: ColorProperty = None
    line_thickness: ThicknessProperty = None
    segment_points: List[Tuple[int, int]] = field(default_factory=list)
    is_closed: bool = True


@dataclass
class Text(BaseElement):
    """Text element with font and alignment."""
    element_type: Literal["Text"] = field(default="Text", init=False)
    label: Optional[Union[str, str]] = None  # Text content or reference
    font: FontProperty = None
    foreground: ColorProperty = None
    horizontal_alignment: str = "Left"  # Left, Center, Right
    vertical_alignment: str = "Top"     # Top, Center, Bottom
    text_wrapping: bool = False


@dataclass
class DataLink(BaseElement):
    """
    Data-bound element (displays live data values).

    For Phase 1, we just parse the structure.
    Actual data resolution deferred to future phases.
    """
    element_type: Literal["DataLink"] = field(default="DataLink", init=False)
    data_source: Optional[str] = None      # Expression like "DVSYS[\"path\"]"
    data_link_type: str = "String"         # String, ScaledNumeric, etc.
    font: FontProperty = None
    foreground: ColorProperty = None
    horizontal_alignment: str = "Left"
    # Scale info for numeric types
    scale_low: Optional[float] = None
    scale_high: Optional[float] = None
    decimal_places: int = 0


@dataclass
class Image(BaseElement):
    """Image element (references external image resource)."""
    element_type: Literal["Image"] = field(default="Image", init=False)
    source_image: Optional[str] = None  # Reference like "GL.Library.S_SimulationIcon"


@dataclass
class Connector(BaseElement):
    """Connector element for pipe routing with polyline segments."""
    element_type: Literal["Connector"] = field(default="Connector", init=False)
    line_color: ColorProperty = None
    line_thickness: ThicknessProperty = None
    segment_points: List[Tuple[int, int]] = field(default_factory=list)


@dataclass
class Ellipse(BaseElement):
    """Ellipse shape element."""
    element_type: Literal["Ellipse"] = field(default="Ellipse", init=False)
    fill_color: ColorProperty = None
    line_color: ColorProperty = None
    line_thickness: ThicknessProperty = None


@dataclass
class Button(BaseElement):
    """
    Button element with label text.

    Renders as a rectangle with centered text. Width/Height may be
    GL.* references (stored as 0 with reference string for warning).
    """
    element_type: Literal["Button"] = field(default="Button", init=False)
    fill_color: ColorProperty = None
    line_color: ColorProperty = None
    line_thickness: ThicknessProperty = None
    foreground: ColorProperty = None  # Text color
    label: Optional[str] = None       # Button text (may be reference)
    font: FontProperty = None