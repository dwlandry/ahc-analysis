"""
Session cache for resolved AHC content.

Caches resolved Gem definitions and SharedValue styles during a single render session
to avoid repeated database queries and decompression.
"""

from typing import Any, Dict, Optional


class SessionCache:
    """
    Cache for resolved content during a single render session.

    Stores:
    - Gem definitions: definition string -> decompressed XML content
    - Style values: reference string -> resolved value (ColorValue, int, etc.)

    Example:
        cache = SessionCache()
        cache.set_gem("Library.REACTOR_VESSEL4", "<GemClass>...</GemClass>")
        xml = cache.get_gem("Library.REACTOR_VESSEL4")

        cache.set_style("GL.Library.S_VesselColor", color_value)
        color = cache.get_style("GL.Library.S_VesselColor")
    """

    def __init__(self):
        """Initialize empty caches for gems and styles."""
        self._gems: Dict[str, str] = {}
        self._styles: Dict[str, Any] = {}

    def get_gem(self, definition: str) -> Optional[str]:
        """
        Get cached gem XML content.

        Args:
            definition: Gem definition string (e.g., "Library.REACTOR_VESSEL4")

        Returns:
            Cached XML content or None if not cached
        """
        return self._gems.get(definition)

    def set_gem(self, definition: str, xml_content: str) -> None:
        """
        Cache gem XML content.

        Args:
            definition: Gem definition string (e.g., "Library.REACTOR_VESSEL4")
            xml_content: Decompressed XML content
        """
        self._gems[definition] = xml_content

    def get_style(self, reference: str) -> Optional[Any]:
        """
        Get cached style value.

        Args:
            reference: Style reference string (e.g., "GL.Library.S_VesselColor")

        Returns:
            Cached value (ColorValue, int, etc.) or None if not cached
        """
        return self._styles.get(reference)

    def set_style(self, reference: str, value: Any) -> None:
        """
        Cache style value.

        Args:
            reference: Style reference string (e.g., "GL.Library.S_VesselColor")
            value: Resolved value (ColorValue, int, etc.)
        """
        self._styles[reference] = value

    def clear(self) -> None:
        """Clear all cached content."""
        self._gems.clear()
        self._styles.clear()
