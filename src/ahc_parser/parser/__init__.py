"""AHC XML parsing modules."""

from .xml_parser import parse_ahc_file, parse_ahc_string
from .element_handlers import parse_element, register_handler
from .property_parser import (
    get_property_value,
    get_int_property,
    get_bool_property,
    get_str_property,
    get_color_property,
    get_segment_points,
)

__all__ = [
    "parse_ahc_file",
    "parse_ahc_string",
    "parse_element",
    "register_handler",
    "get_property_value",
    "get_int_property",
    "get_bool_property",
    "get_str_property",
    "get_color_property",
    "get_segment_points",
]
