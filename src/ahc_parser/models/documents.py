"""
Document models for AHC file types.

Each AHC file has a root element that determines its type:
- Display (.di): Main process graphics displays
- GemClass (.gc): Reusable component definitions
- StandardValue (.sv): Shared style/value definitions
- ContextualDisplay (.cd): Control displays with context binding
- LayoutTemplate (.lot): Layout templates

All document types can contain elements in ContainedElements.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Literal

from .base import BaseElement


@dataclass
class DocumentMetadata:
    """Metadata common to all AHC documents."""
    last_edit_user: Optional[str] = None
    last_edit_time: Optional[str] = None


@dataclass
class Display(BaseElement):
    """
    Display document - main process graphics.

    Root element for .di files. Contains the visual elements
    that make up a process display (Overview, Control, Detail).
    """
    element_type: Literal["Display"] = field(default="Display", init=False)
    path: str = ""  # e.g., "Graphics.Displays.BLENDING"
    schema_version: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    metadata: DocumentMetadata = field(default_factory=DocumentMetadata)
    contained_elements: List[BaseElement] = field(default_factory=list)
    background_color: Optional[str] = None  # GL.Library.* reference or direct color


@dataclass
class GemClass(BaseElement):
    """
    GemClass document - reusable component definition.

    Root element for .gc files. Defines a component that can be
    instantiated as Gem elements in displays.
    """
    element_type: Literal["GemClass"] = field(default="GemClass", init=False)
    path: str = ""  # e.g., "Graphics.Libraries.Library.GEMClasses.Emerson.Equipment"
    schema_version: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    gem_version: Optional[str] = None
    metadata: DocumentMetadata = field(default_factory=DocumentMetadata)
    contained_elements: List[BaseElement] = field(default_factory=list)
    # GemClass can define custom properties (configuration pane)
    property_definitions: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StandardValue(BaseElement):
    """
    StandardValue document - shared style definition.

    Root element for .sv files. Defines shared values like colors,
    fonts, and strings that can be referenced as GL.Library.*.
    """
    element_type: Literal["StandardValue"] = field(default="StandardValue", init=False)
    path: str = ""  # e.g., "Graphics.Libraries.Library.Standards.Emerson.Common"
    schema_version: Optional[str] = None
    standard_value_type: str = ""  # "LocalizableString", "SolidColorBrush", "Double", etc.
    title: Optional[str] = None
    description: Optional[str] = None
    metadata: DocumentMetadata = field(default_factory=DocumentMetadata)
    # The actual value - type depends on standard_value_type
    value: Optional[Any] = None


@dataclass
class ContextualDisplay(BaseElement):
    """
    ContextualDisplay document - context-bound control display.

    Root element for .cd files. Similar to Display but designed
    for faceplate/control contexts with data binding.
    """
    element_type: Literal["ContextualDisplay"] = field(default="ContextualDisplay", init=False)
    path: str = ""
    schema_version: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    metadata: DocumentMetadata = field(default_factory=DocumentMetadata)
    contained_elements: List[BaseElement] = field(default_factory=list)
    # Context properties for data binding
    context_properties: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LayoutTemplate(BaseElement):
    """
    LayoutTemplate document - display layout template.

    Root element for .lot files. Defines layout structure
    for multiple displays.
    """
    element_type: Literal["LayoutTemplate"] = field(default="LayoutTemplate", init=False)
    path: str = ""
    schema_version: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    metadata: DocumentMetadata = field(default_factory=DocumentMetadata)
    contained_elements: List[BaseElement] = field(default_factory=list)


# Type alias for any document type
DocumentType = Display | GemClass | StandardValue | ContextualDisplay | LayoutTemplate


def get_document_type_from_tag(tag: str) -> type:
    """
    Map XML root tag to document class.

    Args:
        tag: XML root element tag name

    Returns:
        Appropriate document class

    Raises:
        ValueError: If tag is not a recognized document type
    """
    mapping = {
        "Display": Display,
        "GemClass": GemClass,
        "StandardValue": StandardValue,
        "ContextualDisplay": ContextualDisplay,
        "LayoutTemplate": LayoutTemplate,
    }
    if tag not in mapping:
        raise ValueError(f"Unknown document type: {tag}")
    return mapping[tag]
