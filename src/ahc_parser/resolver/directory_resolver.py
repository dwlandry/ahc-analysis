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
