"""
Dependency manifest for tracking resolution outcomes.

Generates JSON manifests alongside HTML output to provide visibility
into what resolved and what failed during rendering.
"""

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict, List, Union


@dataclass
class DependencyManifest:
    """
    Manifest tracking resolved and unresolved dependencies.

    Records:
    - Resolved gems and styles (successfully found in database)
    - Unresolved items with reasons (not found, parse error, etc.)
    - Warnings from the render process

    Example:
        manifest = DependencyManifest(display="BLEND03_OVERVIEW")
        manifest.add_resolved_gem("Library.Component1")
        manifest.add_unresolved_gem("Missing.Component", "not found in database")
        manifest.add_warning("Deprecated element type")

        print(manifest.to_json())
        manifest.write("output/manifest.json")
    """

    display: str
    resolved: Dict[str, List[str]] = field(
        default_factory=lambda: {"gems": [], "styles": []}
    )
    unresolved: Dict[str, List[Dict[str, str]]] = field(
        default_factory=lambda: {"gems": [], "styles": []}
    )
    missing_displays: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def add_resolved_gem(self, name: str) -> None:
        """
        Record a successfully resolved gem.

        Args:
            name: Gem definition name (e.g., "Library.REACTOR_VESSEL4")
        """
        if name not in self.resolved["gems"]:
            self.resolved["gems"].append(name)

    def add_unresolved_gem(self, name: str, reason: str) -> None:
        """
        Record an unresolved gem with the reason for failure.

        Args:
            name: Gem definition name
            reason: Why resolution failed (e.g., "not found in database")
        """
        self.unresolved["gems"].append({"name": name, "reason": reason})

    def add_resolved_style(self, ref: str) -> None:
        """
        Record a successfully resolved style reference.

        Args:
            ref: Style reference (e.g., "GL.Library.S_VesselColor")
        """
        if ref not in self.resolved["styles"]:
            self.resolved["styles"].append(ref)

    def add_unresolved_style(self, ref: str, reason: str) -> None:
        """
        Record an unresolved style with the reason for failure.

        Args:
            ref: Style reference
            reason: Why resolution failed
        """
        self.unresolved["styles"].append({"ref": ref, "reason": reason})

    def add_warning(self, msg: str) -> None:
        """
        Add a warning message to the manifest.

        Args:
            msg: Warning message text
        """
        self.warnings.append(msg)

    def add_missing_display(self, display_name: str) -> None:
        """
        Add a missing navigation target display.

        Args:
            display_name: Name of the display that could not be found
        """
        if display_name not in self.missing_displays:
            self.missing_displays.append(display_name)

    def to_dict(self) -> dict:
        """
        Convert manifest to dictionary.

        Returns:
            Dictionary representation of manifest
        """
        return asdict(self)

    def to_json(self, pretty: bool = True) -> str:
        """
        Convert manifest to JSON string.

        Args:
            pretty: If True, format with indentation (default True)

        Returns:
            JSON string representation
        """
        indent = 2 if pretty else None
        return json.dumps(self.to_dict(), indent=indent)

    def write(self, path: Union[str, Path]) -> None:
        """
        Write manifest to JSON file.

        Args:
            path: Path to write JSON file
        """
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_json(), encoding="utf-8")
