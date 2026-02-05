"""
Container models for AHC graphics.

Containers hold children elements and form the tree structure.
- Group: Visual container with children at relative positions
- Gem: Reference to external GemClass definition with custom property values
- UnknownElement: Fallback for unrecognized elements (lenient parsing)
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Literal, TYPE_CHECKING

from .base import BaseElement

if TYPE_CHECKING:
    # Forward reference to avoid circular imports
    Element = BaseElement


@dataclass
class Group(BaseElement):
    """
    Group container with child elements.

    Children are positioned relative to the group's X/Y.
    Maintains z-order: first child is bottom, last is top.
    """
    element_type: Literal["Group"] = field(default="Group", init=False)
    children: List['BaseElement'] = field(default_factory=list)
    # Groups can have visibility animations - track presence for Phase 2
    has_visibility_animation: bool = False


@dataclass
class Gem(BaseElement):
    """
    Reference to an external GemClass definition.

    Gems are reusable components defined elsewhere (in database or other files).
    The definition path identifies which GemClass to instantiate.
    Custom properties override GemClass defaults.

    Resolution of the actual GemClass content happens in Phase 3.
    """
    element_type: Literal["Gem"] = field(default="Gem", init=False)
    definition: Optional[str] = None  # Path like "Library.REACTOR_VESSEL4"
    custom_properties: Dict[str, Any] = field(default_factory=dict)
    # Gems can contain child elements that override/extend the definition
    children: List['BaseElement'] = field(default_factory=list)


@dataclass
class UnknownElement(BaseElement):
    """
    Fallback for unrecognized element types.

    Preserves the raw XML tag name and captures all properties
    as a dictionary. Allows lenient parsing without data loss.

    Warning is generated when these are created.
    """
    element_type: Literal["Unknown"] = field(default="Unknown", init=False)
    original_tag: str = ""  # The actual XML tag name
    raw_properties: Dict[str, str] = field(default_factory=dict)
    raw_xml: Optional[str] = None  # Optional: preserve raw XML string


@dataclass
class EmbeddedGem(BaseElement):
    """
    EmbeddedGem with inline child elements.

    Unlike Gem (which references external definition), EmbeddedGem
    contains its children directly in the XML via Children element.
    Similar to Group but represents a reusable component instance.
    """
    element_type: Literal["EmbeddedGem"] = field(default="EmbeddedGem", init=False)
    children: List['BaseElement'] = field(default_factory=list)
    gem_version: Optional[str] = None


# Type alias for any element (for type hints)
AnyElement = BaseElement  # Union would be more specific but complex
