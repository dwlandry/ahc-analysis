"""
Directory-based resolver for Gem definitions and StandardValue styles.

Resolves Gem definitions and style references from loose .ahc files in an export
directory (e.g., Jefferson-FullExport) without requiring database import.

Components:
- DirectoryResolver: Builds and maintains filename index for .gc.ahc and .sv.ahc files
- DirectoryGemResolver: Resolves Gem definitions from .gc.ahc files
- DirectoryStyleResolver: Resolves style references from .sv.ahc files

Usage:
    from pathlib import Path
    from ahc_parser.resolver import (
        DirectoryResolver, DirectoryGemResolver, DirectoryStyleResolver,
        SessionCache, ResolutionContext
    )

    dir_resolver = DirectoryResolver(Path('samples/Jefferson-FullExport'))
    cache = SessionCache()

    # Resolve a gem
    gem_resolver = DirectoryGemResolver(dir_resolver, cache)
    ctx = ResolutionContext()
    result = gem_resolver.resolve("Jefferson_Library.Valve_NoControl_", ctx)

    # Resolve a style
    style_resolver = DirectoryStyleResolver(dir_resolver, cache)
    color = style_resolver.resolve("GL.Library.S_PipeColor")
"""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Union

from lxml import etree

from ..converters.colors import ColorValue, parse_color
from ..errors import ParseWarning
from ..models.base import BaseElement
from ..parser.element_handlers import parse_element
from .cache import SessionCache
from .gem_resolver import ResolvedGem
from .resolution_context import ResolutionContext

logger = logging.getLogger(__name__)


def _definition_to_filename(definition: str) -> str:
    """
    Convert Gem definition to expected filename stem.

    The AHC export names files by replacing the first '.' with '_'.

    Examples:
        Jefferson_Library.Valve_NoControl_ -> Jefferson_Library_Valve_NoControl_
        Library.CD_Pipe -> Library_CD_Pipe
        Library.Window_Title -> Library_Window_Title

    Args:
        definition: Gem definition path (e.g., "Library.CD_Pipe")

    Returns:
        Filename stem without extension (e.g., "Library_CD_Pipe")
    """
    return definition.replace(".", "_", 1)


def _reference_to_filename(reference: str) -> str:
    """
    Convert GL.Library.* reference to expected filename stem.

    Style references start with "GL." prefix which is stripped, then
    the first remaining '.' is replaced with '_'.

    Examples:
        GL.Library.S_PipeColor -> Library_S_PipeColor
        GL.Library.S_DispBackColor -> Library_S_DispBackColor

    Args:
        reference: Style reference (e.g., "GL.Library.S_PipeColor")

    Returns:
        Filename stem without extension (e.g., "Library_S_PipeColor")
    """
    if reference.startswith("GL."):
        return reference[3:].replace(".", "_", 1)
    return reference.replace(".", "_", 1)


@dataclass
class DirectoryResolver:
    """
    Builds and maintains filename index for directory-based resolution.

    Scans the directory for .gc.ahc (gem) and .sv.ahc (style) files,
    building a case-insensitive index mapping filenames to paths.

    The index is built lazily on first access to avoid startup cost.

    Example:
        dir_resolver = DirectoryResolver(Path('samples/Jefferson-FullExport'))
        path = dir_resolver.get_gem_path("Jefferson_Library.Valve_NoControl_")
        if path:
            content = path.read_text(encoding="utf-8")
    """

    directory: Path
    _gem_paths: Dict[str, Path] = field(default_factory=dict, init=False)
    _style_paths: Dict[str, Path] = field(default_factory=dict, init=False)
    _index_built: bool = field(default=False, init=False)

    def _build_index(self) -> None:
        """
        Build filename-to-path index for .gc.ahc and .sv.ahc files.

        Scans the directory once and stores paths keyed by lowercase filename stem.
        This enables case-insensitive lookups.
        """
        if self._index_built:
            return

        # Index gem class files
        for path in self.directory.glob("*.gc.ahc"):
            # Example: Jefferson_Library_Valve_NoControl_.gc.ahc
            # stem = Jefferson_Library_Valve_NoControl_.gc
            # We need just: Jefferson_Library_Valve_NoControl_
            stem = path.stem  # Removes .ahc
            if stem.endswith(".gc"):
                stem = stem[:-3]  # Remove .gc
            self._gem_paths[stem.lower()] = path

        # Index standard value files
        for path in self.directory.glob("*.sv.ahc"):
            # Example: Library_S_PipeColor.sv.ahc
            # stem = Library_S_PipeColor.sv
            # We need just: Library_S_PipeColor
            stem = path.stem  # Removes .ahc
            if stem.endswith(".sv"):
                stem = stem[:-3]  # Remove .sv
            self._style_paths[stem.lower()] = path

        self._index_built = True
        logger.debug(
            f"DirectoryResolver: indexed {len(self._gem_paths)} gems, "
            f"{len(self._style_paths)} styles from {self.directory}"
        )

    def get_gem_path(self, definition: str) -> Optional[Path]:
        """
        Get file path for a Gem definition.

        Builds index on first access, then looks up the definition.

        Args:
            definition: Gem definition (e.g., "Jefferson_Library.Valve_NoControl_")

        Returns:
            Path to .gc.ahc file, or None if not found
        """
        self._build_index()
        filename = _definition_to_filename(definition)
        return self._gem_paths.get(filename.lower())

    def get_style_path(self, reference: str) -> Optional[Path]:
        """
        Get file path for a style reference.

        Builds index on first access, then looks up the reference.

        Args:
            reference: Style reference (e.g., "GL.Library.S_PipeColor")

        Returns:
            Path to .sv.ahc file, or None if not found
        """
        self._build_index()
        filename = _reference_to_filename(reference)
        return self._style_paths.get(filename.lower())

    @property
    def gem_count(self) -> int:
        """Number of gem files indexed."""
        self._build_index()
        return len(self._gem_paths)

    @property
    def style_count(self) -> int:
        """Number of style files indexed."""
        self._build_index()
        return len(self._style_paths)


class DirectoryGemResolver:
    """
    Resolver for Gem definitions from directory-based .gc.ahc files.

    Same interface as GemResolver but uses filesystem instead of database.
    Includes cycle detection via ResolutionContext and session caching.

    Example:
        dir_resolver = DirectoryResolver(Path('samples/Jefferson-FullExport'))
        cache = SessionCache()
        gem_resolver = DirectoryGemResolver(dir_resolver, cache)

        ctx = ResolutionContext()
        result = gem_resolver.resolve("Jefferson_Library.Valve_NoControl_", ctx)
        if result:
            for elem in result.elements:
                print(elem.name)
    """

    def __init__(self, dir_resolver: DirectoryResolver, cache: SessionCache):
        """
        Initialize DirectoryGemResolver.

        Args:
            dir_resolver: DirectoryResolver for path lookups
            cache: Session cache for storing resolved gems
        """
        self._dir = dir_resolver
        self._cache = cache

    def resolve(
        self,
        definition: str,
        res_ctx: ResolutionContext
    ) -> Optional[ResolvedGem]:
        """
        Resolve a Gem definition to its elements.

        Args:
            definition: Gem definition string (e.g., "Jefferson_Library.Valve_NoControl_")
            res_ctx: Resolution context for cycle/depth tracking

        Returns:
            ResolvedGem with elements list, or None if:
            - Circular reference detected
            - Depth limit exceeded
            - Gem not found in directory
            - Parse error occurred
        """
        # Check for cycles and depth
        can_resolve, error_msg = res_ctx.can_resolve(definition)
        if not can_resolve:
            res_ctx.warnings.append(error_msg)
            logger.warning(f"DirectoryGemResolver: {error_msg}")
            return None

        # Check if we have cached XML
        cached_xml = self._cache.get_gem(definition)
        if cached_xml is not None:
            return self._parse_gemclass(cached_xml, definition, res_ctx.push(definition))

        # Look up file path
        path = self._dir.get_gem_path(definition)
        if path is None:
            logger.debug(f"DirectoryGemResolver: Gem not found: {definition}")
            return None

        # Read file content
        try:
            xml_content = path.read_text(encoding="utf-8")
        except IOError as e:
            logger.warning(f"DirectoryGemResolver: Failed to read {path}: {e}")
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
            xml_content: XML string from .gc.ahc file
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
            logger.warning(f"DirectoryGemResolver: XML parse error for {definition}: {e}")
            res_ctx.warnings.append(f"XML parse error for {definition}: {e}")
            return None
        except Exception as e:
            logger.warning(f"DirectoryGemResolver: Unexpected error parsing {definition}: {e}")
            res_ctx.warnings.append(f"Unexpected error parsing {definition}: {e}")
            return None


class DirectoryStyleResolver:
    """
    Resolver for style references from directory-based .sv.ahc files.

    Same interface as StyleResolver but uses filesystem instead of database.
    Results are cached in SessionCache for session reuse.

    Example:
        dir_resolver = DirectoryResolver(Path('samples/Jefferson-FullExport'))
        cache = SessionCache()
        style_resolver = DirectoryStyleResolver(dir_resolver, cache)

        color = style_resolver.resolve("GL.Library.S_PipeColor")
        if color and isinstance(color, ColorValue):
            print(color.to_css_rgba())
    """

    def __init__(self, dir_resolver: DirectoryResolver, cache: SessionCache):
        """
        Initialize DirectoryStyleResolver.

        Args:
            dir_resolver: DirectoryResolver for path lookups
            cache: Session cache for storing resolved styles
        """
        self._dir = dir_resolver
        self._cache = cache

    def resolve(self, reference: str) -> Optional[Union[ColorValue, int, str]]:
        """
        Resolve a style reference to its concrete value.

        Checks cache first, then reads and parses file if not cached.

        Args:
            reference: Style reference (e.g., "GL.Library.S_PipeColor")

        Returns:
            Resolved value (ColorValue, int, or str), or None if not found
        """
        # Check cache first
        cached = self._cache.get_style(reference)
        if cached is not None:
            return cached

        # Look up file path
        path = self._dir.get_style_path(reference)
        if path is None:
            return None

        # Read file content
        try:
            xml_content = path.read_text(encoding="utf-8")
        except IOError as e:
            logger.warning(f"DirectoryStyleResolver: Failed to read {path}: {e}")
            return None

        # Extract value from XML
        value = self._extract_value(xml_content)

        # Cache result (even if None, but we skip None to allow retry)
        if value is not None:
            self._cache.set_style(reference, value)

        return value

    def _extract_value(self, xml_content: str) -> Optional[Union[ColorValue, int, str]]:
        """
        Extract value from StandardValue XML content.

        Searches in this order:
        1. Default value: <Value><Value><SolidColorBrush><Color> for colors
        2. Default value: <Value><Value> for integers/strings
        3. Theme values: <ThemeValues><ThemeValue><Value> paths as fallback

        Args:
            xml_content: XML string from .sv.ahc file

        Returns:
            Extracted value (ColorValue, int, or str), or None if not found
        """
        try:
            parser = etree.XMLParser(huge_tree=True)
            root = etree.fromstring(xml_content.encode('utf-8'), parser=parser)
        except etree.XMLSyntaxError as e:
            logger.warning(f"DirectoryStyleResolver: XML parse error: {e}")
            return None

        # Try default value path first
        value = self._extract_from_default(root)
        if value is not None:
            return value

        # Fall back to theme values
        return self._extract_from_theme(root)

    def _extract_from_default(
        self, root: etree._Element
    ) -> Optional[Union[ColorValue, int, str]]:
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

    def _extract_from_theme(
        self, root: etree._Element
    ) -> Optional[Union[ColorValue, int, str]]:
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
