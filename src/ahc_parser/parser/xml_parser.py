"""
Main AHC XML parser.

Parses complete AHC files (Display, GemClass, StandardValue, etc.)
into structured data models.
"""

from pathlib import Path
from typing import List, Optional, Union
from lxml import etree

from ..models.documents import (
    Display, GemClass, StandardValue, ContextualDisplay, LayoutTemplate,
    DocumentMetadata
)
from ..models.base import BaseElement
from ..errors import ParseResult, ParseWarning, ParseError, WarningSeverity
from .element_handlers import parse_element
from .property_parser import get_property_value, get_str_property


# Expected schema version prefix
EXPECTED_SCHEMA_PREFIX = "14.3."


def parse_ahc_file(file_path: Union[str, Path]) -> ParseResult:
    """
    Parse an AHC file into a structured data model.

    Args:
        file_path: Path to the AHC file

    Returns:
        ParseResult containing the parsed document and any warnings

    Raises:
        ParseError: If the XML is malformed (fatal)
    """
    file_path = Path(file_path)
    warnings: List[ParseWarning] = []

    # Use huge_tree=True to handle large AHC files (some have very large text nodes)
    parser = etree.XMLParser(huge_tree=True)
    try:
        tree = etree.parse(str(file_path), parser)
        root = tree.getroot()
    except etree.XMLSyntaxError as e:
        raise ParseError(f"Malformed XML in {file_path}: {e}") from e

    return _parse_root(root, str(file_path), warnings)


def parse_ahc_string(xml_content: str, source_name: str = "<string>") -> ParseResult:
    """
    Parse AHC XML from a string.

    Args:
        xml_content: XML content as string
        source_name: Name to use in warnings (e.g., file path)

    Returns:
        ParseResult containing the parsed document and any warnings

    Raises:
        ParseError: If the XML is malformed (fatal)
    """
    warnings: List[ParseWarning] = []

    # Use huge_tree=True to handle large AHC content
    parser = etree.XMLParser(huge_tree=True)
    try:
        root = etree.fromstring(xml_content.encode('utf-8'), parser)
    except etree.XMLSyntaxError as e:
        raise ParseError(f"Malformed XML in {source_name}: {e}") from e

    return _parse_root(root, source_name, warnings)


def _parse_root(
    root: etree._Element,
    source_name: str,
    warnings: List[ParseWarning]
) -> ParseResult:
    """Parse the root element and return result."""
    schema_version = root.get("SchemaVersion")

    # Warn if unexpected schema version
    if schema_version and not schema_version.startswith(EXPECTED_SCHEMA_PREFIX):
        warnings.append(ParseWarning(
            file_path=source_name,
            line_number=1,
            message=f"Unexpected schema version: {schema_version} (tested with {EXPECTED_SCHEMA_PREFIX}x)",
            severity=WarningSeverity.WARNING
        ))

    # Parse metadata
    metadata = _parse_metadata(root)

    # Parse based on document type
    doc_tag = root.tag
    document: BaseElement

    if doc_tag == "Display":
        document = _parse_display(root, metadata, warnings)
    elif doc_tag == "GemClass":
        document = _parse_gem_class(root, metadata, warnings)
    elif doc_tag == "StandardValue":
        document = _parse_standard_value(root, metadata, warnings)
    elif doc_tag == "ContextualDisplay":
        document = _parse_contextual_display(root, metadata, warnings)
    elif doc_tag == "LayoutTemplate":
        document = _parse_layout_template(root, metadata, warnings)
    else:
        warnings.append(ParseWarning(
            file_path=source_name,
            line_number=1,
            message=f"Unknown document type: {doc_tag}",
            severity=WarningSeverity.ERROR
        ))
        # Create a minimal Display as fallback
        document = Display(name=root.get("Name", "Unknown"))

    # Set file path in all warnings
    for w in warnings:
        if not w.file_path:
            w.file_path = source_name

    return ParseResult(
        document=document,
        warnings=warnings,
        schema_version=schema_version
    )


def _parse_metadata(root: etree._Element) -> DocumentMetadata:
    """Extract metadata from document root."""
    metadata = DocumentMetadata()
    meta_elem = root.find("Metadata")
    if meta_elem is not None:
        user_elem = meta_elem.find("LastEditUser")
        if user_elem is not None and user_elem.text:
            metadata.last_edit_user = user_elem.text.strip()
        time_elem = meta_elem.find("LastEditTime")
        if time_elem is not None and time_elem.text:
            metadata.last_edit_time = time_elem.text.strip()
    return metadata


def _get_title(root: etree._Element) -> Optional[str]:
    """Extract title from LanguageValues structure."""
    title_elem = root.find("Title")
    if title_elem is None:
        return None
    lang_values = title_elem.find("LanguageValues")
    if lang_values is None:
        return None
    en_value = lang_values.find("LanguageValue[@Name='en']")
    if en_value is None:
        # Try first LanguageValue
        en_value = lang_values.find("LanguageValue")
    if en_value is not None:
        content = en_value.find("Content")
        if content is not None and content.text:
            return content.text.strip()
    return None


def _get_description(root: etree._Element) -> Optional[str]:
    """Extract description from LanguageValues structure."""
    desc_elem = root.find("Description")
    if desc_elem is None:
        return None
    lang_values = desc_elem.find("LanguageValues")
    if lang_values is None:
        return None
    en_value = lang_values.find("LanguageValue[@Name='en']")
    if en_value is None:
        en_value = lang_values.find("LanguageValue")
    if en_value is not None:
        content = en_value.find("Content")
        if content is not None and content.text:
            return content.text.strip()
    return None


def _parse_contained_elements(
    root: etree._Element,
    warnings: List[ParseWarning]
) -> List[BaseElement]:
    """Parse ContainedElements or Children."""
    elements = []
    container = root.find("ContainedElements")
    if container is None:
        container = root.find("Children")
    if container is not None:
        for child in container:
            parsed = parse_element(child, warnings)
            elements.append(parsed)
    return elements


def _parse_display(
    root: etree._Element,
    metadata: DocumentMetadata,
    warnings: List[ParseWarning]
) -> Display:
    """Parse Display document."""
    # Parse background color reference
    background_color = None
    bg_elem = root.find("BackgroundColor")
    if bg_elem is not None:
        ref_elem = bg_elem.find("Reference")
        if ref_elem is not None and ref_elem.text:
            background_color = ref_elem.text.strip()
        else:
            # Could be direct Value - check for color
            value_elem = bg_elem.find("Value")
            if value_elem is not None and value_elem.text:
                background_color = value_elem.text.strip()

    return Display(
        name=root.get("Name", "Unnamed_Display"),
        x=0,
        y=0,
        width=0,  # Displays don't have explicit width/height in root
        height=0,
        path=root.get("Path", ""),
        schema_version=root.get("SchemaVersion"),
        title=_get_title(root),
        description=_get_description(root),
        metadata=metadata,
        contained_elements=_parse_contained_elements(root, warnings),
        background_color=background_color,
    )


def _parse_gem_class(
    root: etree._Element,
    metadata: DocumentMetadata,
    warnings: List[ParseWarning]
) -> GemClass:
    """Parse GemClass document."""
    # Get gem width/height from root properties
    width_val = get_property_value(root, "Width")
    height_val = get_property_value(root, "Height")

    return GemClass(
        name=root.get("Name", "Unnamed_GemClass"),
        x=0,
        y=0,
        width=int(width_val) if isinstance(width_val, str) and width_val.isdigit() else 0,
        height=int(height_val) if isinstance(height_val, str) and height_val.isdigit() else 0,
        path=root.get("Path", ""),
        schema_version=root.get("SchemaVersion"),
        title=_get_title(root),
        description=_get_description(root),
        gem_version=get_str_property(root, "GemVersion") or None,
        metadata=metadata,
        contained_elements=_parse_contained_elements(root, warnings)
    )


def _parse_standard_value(
    root: etree._Element,
    metadata: DocumentMetadata,
    warnings: List[ParseWarning]
) -> StandardValue:
    """Parse StandardValue document."""
    # Get the actual value - structure varies by type
    value = None
    value_elem = root.find("Value")
    if value_elem is not None:
        inner_value = value_elem.find("Value")
        if inner_value is not None:
            # Could be GsLocalizedString, color, number, etc.
            localized = inner_value.find("GsLocalizedString")
            if localized is not None:
                lang_values = localized.find("LanguageValues")
                if lang_values is not None:
                    en = lang_values.find("LanguageValue[@Name='en']")
                    if en is None:
                        en = lang_values.find("LanguageValue")
                    if en is not None:
                        content = en.find("Content")
                        if content is not None and content.text:
                            value = content.text.strip()
            elif inner_value.text:
                value = inner_value.text.strip()

    return StandardValue(
        name=root.get("Name", "Unnamed_StandardValue"),
        path=root.get("Path", ""),
        schema_version=root.get("SchemaVersion"),
        standard_value_type=root.get("StandardValueType", ""),
        title=_get_title(root),
        description=_get_description(root),
        metadata=metadata,
        value=value
    )


def _parse_contextual_display(
    root: etree._Element,
    metadata: DocumentMetadata,
    warnings: List[ParseWarning]
) -> ContextualDisplay:
    """Parse ContextualDisplay document."""
    return ContextualDisplay(
        name=root.get("Name", "Unnamed_ContextualDisplay"),
        path=root.get("Path", ""),
        schema_version=root.get("SchemaVersion"),
        title=_get_title(root),
        description=_get_description(root),
        metadata=metadata,
        contained_elements=_parse_contained_elements(root, warnings)
    )


def _parse_layout_template(
    root: etree._Element,
    metadata: DocumentMetadata,
    warnings: List[ParseWarning]
) -> LayoutTemplate:
    """Parse LayoutTemplate document."""
    return LayoutTemplate(
        name=root.get("Name", "Unnamed_LayoutTemplate"),
        path=root.get("Path", ""),
        schema_version=root.get("SchemaVersion"),
        title=_get_title(root),
        description=_get_description(root),
        metadata=metadata,
        contained_elements=_parse_contained_elements(root, warnings)
    )
