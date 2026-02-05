"""
Gem definition resolver for AHC component resolution.

Resolves Gem definition references to their actual element content
from GemClass files stored in the database.
"""

import logging
from dataclasses import dataclass, field
from typing import List, Optional

from lxml import etree

from ..models.base import BaseElement
from ..parser.element_handlers import parse_element
from ..errors import ParseWarning
from .cache import SessionCache
from .database import DatabaseSession
from .resolution_context import ResolutionContext

logger = logging.getLogger(__name__)


@dataclass
class ResolvedGem:
    """
    Result of resolving a Gem definition.

    Contains the parsed elements from the GemClass ContainedElements
    plus dimension information.
    """
    definition: str
    elements: List[BaseElement] = field(default_factory=list)
    width: int = 0  # From GemClass Width property (EMU)
    height: int = 0  # From GemClass Height property (EMU)


class GemResolver:
    """
    Resolver for Gem definitions from the database.

    Looks up GemClass files, parses their ContainedElements,
    and returns ResolvedGem with the element list.

    Features:
    - Cycle detection via ResolutionContext
    - Depth limiting (default 10 levels)
    - Session caching for resolved gems
    - Graceful handling of missing gems

    Example:
        with DatabaseSession("ahc_samples.db") as db:
            cache = SessionCache()
            resolver = GemResolver(db, cache)
            ctx = ResolutionContext()

            result = resolver.resolve("Library.REACTOR_VESSEL4", ctx)
            if result:
                for elem in result.elements:
                    print(elem.name)
    """

    def __init__(self, db: DatabaseSession, cache: SessionCache):
        """
        Initialize GemResolver.

        Args:
            db: Active database session for queries
            cache: Session cache for storing resolved gems
        """
        self._db = db
        self._cache = cache

    def resolve(
        self,
        definition: str,
        res_ctx: ResolutionContext
    ) -> Optional[ResolvedGem]:
        """
        Resolve a Gem definition to its elements.

        Args:
            definition: Gem definition string (e.g., "Library.REACTOR_VESSEL4")
            res_ctx: Resolution context for cycle/depth tracking

        Returns:
            ResolvedGem with elements list, or None if:
            - Circular reference detected
            - Depth limit exceeded
            - Gem not found in database
            - Parse error occurred
        """
        # Check for cycles and depth
        can_resolve, error_msg = res_ctx.can_resolve(definition)
        if not can_resolve:
            res_ctx.warnings.append(error_msg)
            logger.warning(f"GemResolver: {error_msg}")
            return None

        # Check cache first - store ResolvedGem, not just XML
        cache_key = f"resolved:{definition}"
        cached = self._cache.get_gem(cache_key)
        if cached is not None:
            # cached is actually a ResolvedGem stored as string (definition)
            # We need a different cache strategy - use the raw XML cache
            pass

        # Check if we have cached XML
        cached_xml = self._cache.get_gem(definition)
        if cached_xml is not None:
            # Parse cached XML
            return self._parse_gemclass(cached_xml, definition, res_ctx.push(definition))

        # Query database
        pattern = self._definition_to_pattern(definition)
        data = self._db.query_file(pattern)

        if data is None:
            logger.debug(f"GemResolver: Gem not found: {definition} (pattern: {pattern})")
            return None

        # Decompress
        xml_content = self._db.decompress(data)
        if xml_content is None:
            logger.warning(f"GemResolver: Failed to decompress gem: {definition}")
            return None

        # Cache the XML
        self._cache.set_gem(definition, xml_content)

        # Parse and return
        return self._parse_gemclass(xml_content, definition, res_ctx.push(definition))

    def _parse_gemclass(
        self,
        xml_content: str,
        definition: str,
        res_ctx: ResolutionContext
    ) -> Optional[ResolvedGem]:
        """
        Parse GemClass XML and extract elements.

        Args:
            xml_content: Decompressed XML string
            definition: Original definition for result
            res_ctx: Resolution context (with definition pushed)

        Returns:
            ResolvedGem with parsed elements, or None on error
        """
        try:
            parser = etree.XMLParser(huge_tree=True)
            root = etree.fromstring(xml_content.encode('utf-8'), parser)

            # Extract dimensions
            width = 0
            height = 0

            width_elem = root.find("Width/Value")
            if width_elem is not None and width_elem.text:
                try:
                    width = int(width_elem.text)
                except ValueError:
                    pass

            height_elem = root.find("Height/Value")
            if height_elem is not None and height_elem.text:
                try:
                    height = int(height_elem.text)
                except ValueError:
                    pass

            # Parse contained elements
            elements: List[BaseElement] = []
            warnings: List[ParseWarning] = []

            contained = root.find("ContainedElements")
            if contained is not None:
                for child in contained:
                    parsed = parse_element(child, warnings)
                    elements.append(parsed)

            # Add any parse warnings to context
            for warning in warnings:
                res_ctx.warnings.append(f"[{definition}] {warning.message}")

            return ResolvedGem(
                definition=definition,
                elements=elements,
                width=width,
                height=height
            )

        except etree.XMLSyntaxError as e:
            logger.warning(f"GemResolver: XML parse error for {definition}: {e}")
            res_ctx.warnings.append(f"XML parse error for {definition}: {e}")
            return None
        except Exception as e:
            logger.warning(f"GemResolver: Unexpected error parsing {definition}: {e}")
            res_ctx.warnings.append(f"Unexpected error parsing {definition}: {e}")
            return None

    @staticmethod
    def _definition_to_pattern(definition: str) -> str:
        """
        Convert definition string to database query pattern.

        Examples:
            "Library.REACTOR_VESSEL4" -> "%REACTOR_VESSEL4.gc.ahc"
            "Blending.Blend_DataEntry" -> "%Blend_DataEntry.gc.ahc"
            "Graphics.Libraries.HMI.MyGem" -> "%MyGem.gc.ahc"

        Args:
            definition: Gem definition path

        Returns:
            SQL LIKE pattern for database query
        """
        # Extract the last component (gem name)
        # Definition format: "Namespace.GemName" or "Path.To.Gem"
        parts = definition.split(".")
        gem_name = parts[-1] if parts else definition

        return f"%{gem_name}.gc.ahc"
