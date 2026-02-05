"""Base element classes for AHC data model."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class BaseElement:
    """
    Common properties for all AHC elements.

    Coordinates stored in EMU (English Metric Units) as integers
    to preserve precision. Convert to pixels only at render time.

    EMU = English Metric Units
    914,400 EMU per inch
    9,525 EMU per pixel at 96 DPI
    """
    name: str
    element_type: str  # Discriminator for type identification
    x: int = 0         # EMU
    y: int = 0         # EMU
    width: int = 0     # EMU
    height: int = 0    # EMU
    nav_target: Optional[str] = None  # Target display name from OpenDisplayByName interaction
