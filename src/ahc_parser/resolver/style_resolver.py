"""
Style reference resolver for GL.Library.* references.

Resolves style references from SharedValue files stored in the AHC database.
Supports colors (from SolidColorBrush), numeric values (integers), and string values.
"""

import logging
from typing import Optional, Union

from lxml import etree

from ahc_parser.converters.colors import ColorValue, parse_color

from .cache import SessionCache
from .database import DatabaseSession

logger = logging.getLogger(__name__)


class StyleResolver:
    """
    Resolver for GL.Library.* style references.

    Queries SharedValue files from the database, parses XML structure,
    and extracts concrete values (colors, integers, strings).

    Results are cached for session reuse.

    Example:
        with DatabaseSession("ahc_samples.db") as db:
            cache = SessionCache()
            resolver = StyleResolver(db, cache)

            # Resolve a color style
            color = resolver.resolve("GL.Library.S_VesselColor")
            if color and isinstance(color, ColorValue):
                print(color.to_css_rgba())

            # Resolve a numeric style
            thickness = resolver.resolve("GL.Library.S_LineThickness")
            if thickness and isinstance(thickness, int):
                print(f"Line thickness: {thickness}")
    """

    def __init__(self, db: DatabaseSession, cache: SessionCache):
        """
        Initialize style resolver.

        Args:
            db: Active database session for queries
            cache: Session cache for storing resolved values
        """
        self._db = db
        self._cache = cache

    def resolve(self, reference: str) -> Optional[Union[ColorValue, int, str]]:
        """
        Resolve a GL.Library.* reference to its concrete value.

        Checks cache first, then queries database if not cached.

        Args:
            reference: Style reference (e.g., "GL.Library.S_VesselColor")

        Returns:
            Resolved value (ColorValue, int, or str), or None if not found
        """
        # Check cache first
        cached = self._cache.get_style(reference)
        if cached is not None:
            return cached

        # Extract pattern from reference
        pattern = self._reference_to_pattern(reference)

        # Query database
        compressed_data = self._db.query_file(pattern)
        if compressed_data is None:
            # Not found - expected for many references, don't log warning
            return None

        # Decompress
        xml_content = self._db.decompress(compressed_data)
        if xml_content is None:
            logger.warning(f"StyleResolver: failed to decompress {reference}")
            return None

        # Extract value from XML
        value = self._extract_value(xml_content)

        # Cache result (even if None, to avoid repeated lookups)
        if value is not None:
            self._cache.set_style(reference, value)

        return value

    def _reference_to_pattern(self, reference: str) -> str:
        """
        Convert style reference to database search pattern.

        Args:
            reference: Style reference (e.g., "GL.Library.S_VesselColor")

        Returns:
            Database LIKE pattern (e.g., "%S_VesselColor.sv.ahc")
        """
        # Take the last component after splitting by '.'
        name = reference.split('.')[-1]
        return f"%{name}.sv.ahc"

    def _extract_value(self, xml_content: str) -> Optional[Union[ColorValue, int, str]]:
        """
        Extract value from SharedValue XML content.

        Searches in this order:
        1. Default value: <Value><Value><SolidColorBrush><Color> for colors
        2. Default value: <Value><Value> for integers/strings
        3. Theme values: <ThemeValues><ThemeValue><Value> paths as fallback

        Args:
            xml_content: Decompressed SharedValue XML

        Returns:
            Extracted value (ColorValue, int, or str), or None if not found
        """
        try:
            # Parse XML with huge_tree=True for potentially large content
            parser = etree.XMLParser(huge_tree=True)
            root = etree.fromstring(xml_content.encode('utf-8'), parser=parser)
        except etree.XMLSyntaxError as e:
            logger.warning(f"StyleResolver: XML parse error: {e}")
            return None

        # Try default value path first
        value = self._extract_from_default(root)
        if value is not None:
            return value

        # Fall back to theme values
        return self._extract_from_theme(root)

    def _extract_from_default(self, root: etree._Element) -> Optional[Union[ColorValue, int, str]]:
        """
        Extract value from default <Value> path.

        Structure: <StandardValue><Value><Value>...

        Args:
            root: Root XML element

        Returns:
            Extracted value or None
        """
        # Look for SolidColorBrush color first
        color_elems = root.xpath('.//Value/Value/SolidColorBrush/Color')
        if color_elems and color_elems[0].text:
            color = parse_color(color_elems[0].text.strip())
            if color:
                return color

        # Look for direct Value/Value with text content
        value_elems = root.xpath('.//Value/Value')
        for elem in value_elems:
            # Skip if has SolidColorBrush child (already handled)
            if elem.find('SolidColorBrush') is not None:
                continue

            if elem.text:
                text = elem.text.strip()
                if text:
                    # Try to parse as integer
                    try:
                        return int(text)
                    except ValueError:
                        # Return as string
                        return text

        return None

    def _extract_from_theme(self, root: etree._Element) -> Optional[Union[ColorValue, int, str]]:
        """
        Extract value from theme values as fallback.

        Structure: <ThemeValues><ThemeValue Theme="DB"><Value>...

        Args:
            root: Root XML element

        Returns:
            Extracted value or None
        """
        # Look for first theme value with color
        color_elems = root.xpath('.//ThemeValues/ThemeValue/Value/SolidColorBrush/Color')
        if color_elems and color_elems[0].text:
            color = parse_color(color_elems[0].text.strip())
            if color:
                return color

        # Look for first theme value with direct text
        value_elems = root.xpath('.//ThemeValues/ThemeValue/Value')
        for elem in value_elems:
            # Skip if has SolidColorBrush child
            if elem.find('SolidColorBrush') is not None:
                continue

            if elem.text:
                text = elem.text.strip()
                if text:
                    try:
                        return int(text)
                    except ValueError:
                        return text

        return None
