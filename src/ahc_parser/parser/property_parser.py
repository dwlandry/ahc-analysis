"""
Property extraction helpers for AHC XML elements.

AHC properties follow patterns:
- <PropertyName><Value>simple_value</Value></PropertyName>
- <PropertyName><Value><SolidColorBrush><Color>#FF0000</Color></SolidColorBrush></Value></PropertyName>
- <PropertyName><Reference>GL.Library.S_VesselColor</Reference></PropertyName>
"""

from typing import Optional, Union, Tuple, List
from lxml import etree

from ..converters.colors import ColorValue, parse_color


def get_property_value(elem: etree._Element, prop_name: str) -> Optional[Union[str, etree._Element]]:
    """
    Extract property value, handling Value/Reference patterns.

    Args:
        elem: Parent XML element
        prop_name: Name of property to extract (e.g., "FillColor", "Width")

    Returns:
        - String for Reference (e.g., "GL.Library.S_VesselColor")
        - String for simple Value (e.g., "Center", "128016")
        - Element for complex Value (e.g., SolidColorBrush element)
        - None if property doesn't exist
    """
    prop = elem.find(prop_name)
    if prop is None:
        return None

    # Check for Reference first (style references like GL.Library.*)
    ref = prop.find("Reference")
    if ref is not None and ref.text:
        return ref.text.strip()

    # Check for Value
    value = prop.find("Value")
    if value is None:
        return None

    # Value might have child elements (SolidColorBrush, Font, etc.)
    if len(value) > 0:
        return value[0]  # Return the first child element

    # Simple text value
    return value.text.strip() if value.text else None


def get_int_property(elem: etree._Element, prop_name: str, default: int = 0) -> int:
    """
    Extract integer property value (for coordinates, dimensions).

    Args:
        elem: Parent XML element
        prop_name: Name of property
        default: Default value if property missing or not an integer

    Returns:
        Integer value or default
    """
    value = get_property_value(elem, prop_name)
    if value is None:
        return default
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return default
    return default


def get_bool_property(elem: etree._Element, prop_name: str, default: bool = False) -> bool:
    """
    Extract boolean property value.

    Args:
        elem: Parent XML element
        prop_name: Name of property
        default: Default value if property missing

    Returns:
        Boolean value or default
    """
    value = get_property_value(elem, prop_name)
    if value is None:
        return default
    if isinstance(value, str):
        return value.lower() == "true"
    return default


def get_str_property(elem: etree._Element, prop_name: str, default: str = "") -> str:
    """
    Extract string property value.

    Args:
        elem: Parent XML element
        prop_name: Name of property
        default: Default value if property missing

    Returns:
        String value or default
    """
    value = get_property_value(elem, prop_name)
    if value is None:
        return default
    if isinstance(value, str):
        return value
    return default


def get_color_property(
    elem: etree._Element,
    prop_name: str
) -> Tuple[Optional[ColorValue], Optional[str]]:
    """
    Extract color property, handling both direct values and references.

    AHC colors can be:
    - Direct hex: <Value>#AARRGGBB</Value>
    - Wrapped: <Value><SolidColorBrush><Color>#AARRGGBB</Color></SolidColorBrush></Value>
    - Reference: <Reference>GL.Library.S_VesselColor</Reference>

    Args:
        elem: Parent XML element
        prop_name: Name of color property (e.g., "FillColor", "LineColor")

    Returns:
        Tuple of (ColorValue or None, reference_string or None)
        - (ColorValue, None) if direct color found
        - (None, "GL.Library.S_VesselColor") if reference found
        - (None, None) if property missing
    """
    value = get_property_value(elem, prop_name)

    if value is None:
        return (None, None)

    # Reference to style
    if isinstance(value, str) and value.startswith("GL."):
        return (None, value)

    # Direct hex value
    if isinstance(value, str) and (value.startswith("#") or len(value) in (6, 8)):
        color = parse_color(value)
        return (color, None)

    # Wrapped in SolidColorBrush
    if isinstance(value, etree._Element):
        if value.tag == "SolidColorBrush":
            color_elem = value.find("Color")
            if color_elem is not None and color_elem.text:
                color = parse_color(color_elem.text.strip())
                return (color, None)

    return (None, None)


def get_segment_points(elem: etree._Element) -> List[Tuple[int, int]]:
    """
    Extract segment points from SegmentCollection for Freeform/Line elements.

    Args:
        elem: Element with SegmentCollection child

    Returns:
        List of (x, y) coordinate tuples in EMU
    """
    points: List[Tuple[int, int]] = []

    seg_col = elem.find("SegmentCollection")
    if seg_col is None:
        return points

    value = seg_col.find("Value")
    if value is None:
        return points

    ranged = value.find("SegmentRangedCollection")
    if ranged is None:
        return points

    for segment in ranged.findall("LineSegment"):
        point_elem = segment.find("SegmentPoint")
        if point_elem is not None and point_elem.text:
            # Format: "x, y" or "x,y"
            try:
                parts = point_elem.text.replace(" ", "").split(",")
                if len(parts) == 2:
                    x = int(parts[0])
                    y = int(parts[1])
                    points.append((x, y))
            except ValueError:
                continue

    return points
