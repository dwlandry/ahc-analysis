"""Navigation link extraction from AHC interactions.

Parses OpenDisplayByName interactions to extract target display names
for generating HTML anchor links between displays.
"""

import re
from typing import Optional
from lxml import etree

# Pattern to extract display name from DL.DN("DISPLAY_NAME") expression
DL_DN_PATTERN = re.compile(r'DL\.DN\("([^"]+)"\)')


def extract_nav_target(elem: etree._Element) -> Optional[str]:
    """
    Extract navigation target from element's Interactions.

    Looks for OpenDisplayByName interactions and extracts the target
    display name from DL.DN("...") expressions.

    Args:
        elem: lxml element that may contain Interactions

    Returns:
        Target display name if found, None otherwise
    """
    interactions = elem.find("Interactions")
    if interactions is None:
        return None

    for interaction in interactions.findall("Interaction"):
        if interaction.get("Definition") != "OpenDisplayByName":
            continue

        # Find the Display argument with DL.DN expression
        expr_elem = interaction.find(".//MethodArgument[@Name='Display']/ExpressionValue")
        if expr_elem is not None and expr_elem.text:
            match = DL_DN_PATTERN.search(expr_elem.text)
            if match:
                return match.group(1)

    return None
