"""
Element handlers for parsing AHC XML elements.

Uses a registry pattern to dispatch parsing by element tag name.
Each handler converts an lxml element to the appropriate model class.
"""

from typing import Dict, Callable, List, Optional
from lxml import etree

from ..models.base import BaseElement
from ..models.elements import (
    Rectangle, RoundedRectangle, Line, Triangle, Freeform,
    Text, DataLink, Image, FontValue, Connector, Ellipse, Button
)
from ..models.containers import Group, Gem, UnknownElement, EmbeddedGem
from ..errors import ParseWarning, WarningSeverity

from .property_parser import (
    get_property_value, get_int_property, get_bool_property,
    get_str_property, get_color_property, get_segment_points
)
from ..cli.navigation import extract_nav_target


# Type for handler functions
ElementHandler = Callable[[etree._Element, List[ParseWarning]], BaseElement]

# Handler registry
_handlers: Dict[str, ElementHandler] = {}


def register_handler(tag_name: str):
    """Decorator to register element handlers."""
    def decorator(handler: ElementHandler) -> ElementHandler:
        _handlers[tag_name] = handler
        return handler
    return decorator


def parse_element(elem: etree._Element, warnings: List[ParseWarning]) -> BaseElement:
    """
    Parse any element using registered handler.

    Args:
        elem: lxml element to parse
        warnings: List to append warnings to

    Returns:
        Parsed element model instance
    """
    handler = _handlers.get(elem.tag)
    if handler:
        return handler(elem, warnings)
    return _parse_unknown(elem, warnings)


def _parse_unknown(elem: etree._Element, warnings: List[ParseWarning]) -> UnknownElement:
    """Fallback handler for unrecognized elements."""
    warnings.append(ParseWarning(
        file_path="",  # Set by caller
        line_number=elem.sourceline,
        message=f"Unknown element type: {elem.tag}",
        severity=WarningSeverity.WARNING,
        element_name=elem.get("Name", "")
    ))

    # Capture raw properties
    raw_props = {}
    for child in elem:
        value = get_property_value(elem, child.tag)
        if value is not None and isinstance(value, str):
            raw_props[child.tag] = value

    return UnknownElement(
        name=elem.get("Name", f"Unnamed_{elem.tag}"),
        original_tag=elem.tag,
        raw_properties=raw_props
    )


# --- Shape Handlers ---

@register_handler("Rectangle")
def _parse_rectangle(elem: etree._Element, warnings: List[ParseWarning]) -> Rectangle:
    fill_color, fill_ref = get_color_property(elem, "FillColor")
    line_color, line_ref = get_color_property(elem, "LineColor")

    return Rectangle(
        name=elem.get("Name", "Unnamed_Rectangle"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=get_int_property(elem, "Width"),
        height=get_int_property(elem, "Height"),
        fill_color=fill_color or fill_ref,
        line_color=line_color or line_ref,
        line_thickness=get_int_property(elem, "LineThickness") or get_str_property(elem, "LineThickness") or None
    )


@register_handler("RoundedRectangle")
def _parse_rounded_rectangle(elem: etree._Element, warnings: List[ParseWarning]) -> RoundedRectangle:
    fill_color, fill_ref = get_color_property(elem, "FillColor")
    line_color, line_ref = get_color_property(elem, "LineColor")

    return RoundedRectangle(
        name=elem.get("Name", "Unnamed_RoundedRectangle"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=get_int_property(elem, "Width"),
        height=get_int_property(elem, "Height"),
        fill_color=fill_color or fill_ref,
        line_color=line_color or line_ref,
        line_thickness=get_int_property(elem, "LineThickness") or get_str_property(elem, "LineThickness") or None,
        corner_radius_x=get_int_property(elem, "CornerRadiusX"),
        corner_radius_y=get_int_property(elem, "CornerRadiusY")
    )


@register_handler("Line")
def _parse_line(elem: etree._Element, warnings: List[ParseWarning]) -> Line:
    line_color, line_ref = get_color_property(elem, "LineColor")

    return Line(
        name=elem.get("Name", "Unnamed_Line"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=get_int_property(elem, "Width"),
        height=get_int_property(elem, "Height"),
        x2=get_int_property(elem, "X2"),
        y2=get_int_property(elem, "Y2"),
        line_color=line_color or line_ref,
        line_thickness=get_int_property(elem, "LineThickness") or get_str_property(elem, "LineThickness") or None,
        segment_points=get_segment_points(elem)
    )


@register_handler("Triangle")
def _parse_triangle(elem: etree._Element, warnings: List[ParseWarning]) -> Triangle:
    fill_color, fill_ref = get_color_property(elem, "FillColor")
    line_color, line_ref = get_color_property(elem, "LineColor")

    return Triangle(
        name=elem.get("Name", "Unnamed_Triangle"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=get_int_property(elem, "Width"),
        height=get_int_property(elem, "Height"),
        fill_color=fill_color or fill_ref,
        line_color=line_color or line_ref,
        line_thickness=get_int_property(elem, "LineThickness") or get_str_property(elem, "LineThickness") or None
    )


@register_handler("Freeform")
def _parse_freeform(elem: etree._Element, warnings: List[ParseWarning]) -> Freeform:
    fill_color, fill_ref = get_color_property(elem, "FillColor")
    line_color, line_ref = get_color_property(elem, "LineColor")

    return Freeform(
        name=elem.get("Name", "Unnamed_Freeform"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=get_int_property(elem, "Width"),
        height=get_int_property(elem, "Height"),
        fill_color=fill_color or fill_ref,
        line_color=line_color or line_ref,
        line_thickness=get_int_property(elem, "LineThickness") or get_str_property(elem, "LineThickness") or None,
        segment_points=get_segment_points(elem),
        is_closed=get_bool_property(elem, "FreeformIsClosed", True)
    )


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


@register_handler("Ellipse")
def _parse_ellipse(elem: etree._Element, warnings: List[ParseWarning]) -> Ellipse:
    fill_color, fill_ref = get_color_property(elem, "FillColor")
    line_color, line_ref = get_color_property(elem, "LineColor")

    return Ellipse(
        name=elem.get("Name", "Unnamed_Ellipse"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=get_int_property(elem, "Width"),
        height=get_int_property(elem, "Height"),
        fill_color=fill_color or fill_ref,
        line_color=line_color or line_ref,
        line_thickness=get_int_property(elem, "LineThickness") or get_str_property(elem, "LineThickness") or None,
    )


# --- Text Handlers ---

@register_handler("Text")
def _parse_text(elem: etree._Element, warnings: List[ParseWarning]) -> Text:
    fg_color, fg_ref = get_color_property(elem, "Foreground")
    label = get_property_value(elem, "Label")

    return Text(
        name=elem.get("Name", "Unnamed_Text"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=get_int_property(elem, "Width"),
        height=get_int_property(elem, "Height"),
        label=label if isinstance(label, str) else None,
        font=get_str_property(elem, "Font") or None,  # Reference string for now
        foreground=fg_color or fg_ref,
        horizontal_alignment=get_str_property(elem, "HorizontalTextAlignment", "Left"),
        text_wrapping=get_bool_property(elem, "TextWrapping")
    )


@register_handler("DataLink")
def _parse_datalink(elem: etree._Element, warnings: List[ParseWarning]) -> DataLink:
    fg_color, fg_ref = get_color_property(elem, "Foreground")

    return DataLink(
        name=elem.get("Name", "Unnamed_DataLink"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=get_int_property(elem, "Width"),
        height=get_int_property(elem, "Height"),
        data_source=get_str_property(elem, "DataSource") or None,
        data_link_type=get_str_property(elem, "DataLinkType", "String"),
        font=get_str_property(elem, "Font") or None,
        foreground=fg_color or fg_ref,
        horizontal_alignment=get_str_property(elem, "HorizontalTextAlignment", "Left")
    )


@register_handler("Image")
def _parse_image(elem: etree._Element, warnings: List[ParseWarning]) -> Image:
    source = get_property_value(elem, "SourceImage")

    return Image(
        name=elem.get("Name", "Unnamed_Image"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=get_int_property(elem, "Width"),
        height=get_int_property(elem, "Height"),
        source_image=source if isinstance(source, str) else None
    )


# --- Container Handlers ---

@register_handler("Group")
def _parse_group(elem: etree._Element, warnings: List[ParseWarning]) -> Group:
    children = []
    children_elem = elem.find("Children")
    if children_elem is not None:
        for child in children_elem:
            parsed = parse_element(child, warnings)
            children.append(parsed)

    group = Group(
        name=elem.get("Name", "Unnamed_Group"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=get_int_property(elem, "Width"),
        height=get_int_property(elem, "Height"),
        children=children,
        has_visibility_animation=elem.find("Visibility/Animation") is not None
    )
    group.nav_target = extract_nav_target(elem)
    return group


@register_handler("Gem")
def _parse_gem(elem: etree._Element, warnings: List[ParseWarning]) -> Gem:
    definition = elem.get("Definition", "")

    # Parse custom properties from GemPropertyValues
    custom_props = {}
    props_elem = elem.find("GemPropertyValues")
    if props_elem is not None:
        for prop in props_elem:
            prop_name = prop.get("Name")
            prop_value = get_property_value(prop, "Value") or get_str_property(prop, "Value")
            if prop_name and prop_value:
                custom_props[prop_name] = prop_value

    # Gems can have children in ContainedElements
    children = []
    contained = elem.find("ContainedElements")
    if contained is not None:
        for child in contained:
            parsed = parse_element(child, warnings)
            children.append(parsed)

    gem = Gem(
        name=elem.get("Name", "Unnamed_Gem"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=get_int_property(elem, "Width"),
        height=get_int_property(elem, "Height"),
        definition=definition,
        custom_properties=custom_props,
        children=children
    )
    gem.nav_target = extract_nav_target(elem)
    return gem


@register_handler("EmbeddedGem")
def _parse_embedded_gem(elem: etree._Element, warnings: List[ParseWarning]) -> EmbeddedGem:
    """Parse EmbeddedGem with inline children (similar to Group)."""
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
        gem_version=get_str_property(elem, "GemVersion"),
    )


@register_handler("Button")
def _parse_button(elem: etree._Element, warnings: List[ParseWarning]) -> Button:
    """Parse Button element with label and styling."""
    fill_color, fill_ref = get_color_property(elem, "FillColor")
    line_color, line_ref = get_color_property(elem, "LineColor")
    fg_color, fg_ref = get_color_property(elem, "Foreground")

    # Width/Height might be 0 if they're GL.* references
    # Renderer will use defaults in that case
    width = get_int_property(elem, "Width")
    height = get_int_property(elem, "Height")

    # Label may also be a reference
    label = get_property_value(elem, "Label")

    return Button(
        name=elem.get("Name", "Unnamed_Button"),
        x=get_int_property(elem, "X"),
        y=get_int_property(elem, "Y"),
        width=width,
        height=height,
        fill_color=fill_color or fill_ref,
        line_color=line_color or line_ref,
        line_thickness=get_int_property(elem, "LineThickness") or get_str_property(elem, "LineThickness") or None,
        foreground=fg_color or fg_ref,
        label=label if isinstance(label, str) else None,
        font=get_str_property(elem, "Font") or None,
    )
