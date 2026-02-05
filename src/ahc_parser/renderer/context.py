"""Render context for carrying state through rendering operations."""

from dataclasses import dataclass, field
from typing import List, Optional, Union, TYPE_CHECKING

from ..converters.coordinates import emu_to_pixels_float
from ..converters.colors import ColorValue

if TYPE_CHECKING:
    from ..resolver import StyleResolver
    from ..resolver.resolution_context import ResolutionContext
    from ..resolver.directory_resolver import DirectoryResolver
    # GemResolver may not exist yet (parallel plan 03-03)
    try:
        from ..resolver.gem_resolver import GemResolver
    except ImportError:
        GemResolver = None  # type: ignore


@dataclass
class RenderContext:
    """
    Context for rendering operations.

    Carries coordinate transformation state, accumulated warnings,
    and default style values through the render call chain.
    Enables nested group transformations via child contexts.

    Optional resolver references (all None by default) enable:
    - gem_resolver: Resolve Gem definitions to renderable elements
    - style_resolver: Resolve GL.Library.* style references to concrete values
    - resolution_context: Track resolution stack for cycle/depth protection

    Navigation support:
    - available_displays: Set of display names available for linking
    """

    offset_x: float = 0.0  # Accumulated X offset in pixels
    offset_y: float = 0.0  # Accumulated Y offset in pixels
    warnings: List[str] = field(default_factory=list)

    # Navigation: available display targets for link validation
    available_displays: set[str] = field(default_factory=set)

    # Default colors for unresolved references
    default_fill: str = "#333333"
    default_stroke: str = "#666666"
    default_text_color: str = "#FFFFFF"

    # Optional resolver references (Phase 3 integration)
    gem_resolver: Optional["GemResolver"] = None
    style_resolver: Optional["StyleResolver"] = None
    resolution_context: Optional["ResolutionContext"] = None

    # Optional directory resolver for filesystem-based resolution
    directory_resolver: Optional["DirectoryResolver"] = None

    def to_pixels(self, emu: int) -> float:
        """
        Convert EMU to pixels.

        Args:
            emu: Value in English Metric Units

        Returns:
            Value in pixels as float
        """
        return emu_to_pixels_float(emu)

    def to_position(self, emu_x: int, emu_y: int) -> tuple[float, float]:
        """
        Convert EMU coordinates to positioned pixels.

        Applies accumulated offset from parent groups.

        Args:
            emu_x: X coordinate in EMU
            emu_y: Y coordinate in EMU

        Returns:
            Tuple of (x, y) in pixels with offset applied
        """
        return (
            self.to_pixels(emu_x) + self.offset_x,
            self.to_pixels(emu_y) + self.offset_y,
        )

    def child_context(self, group_x: int, group_y: int) -> "RenderContext":
        """
        Create child context for nested group.

        Child context accumulates parent offset plus group position.
        Shares the same warnings list for unified warning collection.
        Propagates resolver references and available_displays to children.

        Args:
            group_x: Group X position in EMU
            group_y: Group Y position in EMU

        Returns:
            New RenderContext with accumulated offset
        """
        return RenderContext(
            offset_x=self.offset_x + self.to_pixels(group_x),
            offset_y=self.offset_y + self.to_pixels(group_y),
            warnings=self.warnings,  # Share warnings list
            available_displays=self.available_displays,  # Share available displays
            default_fill=self.default_fill,
            default_stroke=self.default_stroke,
            default_text_color=self.default_text_color,
            # Propagate resolver references
            gem_resolver=self.gem_resolver,
            style_resolver=self.style_resolver,
            resolution_context=self.resolution_context,
            directory_resolver=self.directory_resolver,
        )

    def resolve_color(
        self,
        color: Optional[Union[ColorValue, str]],
        default: str = "none",
    ) -> str:
        """
        Resolve color to CSS value.

        Handles:
        - None -> return default
        - ColorValue -> return color.to_css_rgba()
        - str starting with "GL." -> attempt style_resolver lookup, fallback to default
        - str starting with "Gem." -> log warning, return default (future: gem property lookup)
        - Other str -> return as-is (assume CSS color)

        Args:
            color: Color value to resolve (ColorValue, string, or None)
            default: Default CSS color if color is None or unresolvable

        Returns:
            CSS color string
        """
        if color is None:
            return default

        if isinstance(color, ColorValue):
            return color.to_css_rgba()

        if isinstance(color, str):
            if color.startswith("GL."):
                # Attempt style resolution if resolver available
                if self.style_resolver is not None:
                    resolved = self.style_resolver.resolve(color)
                    if resolved is not None:
                        if isinstance(resolved, ColorValue):
                            return resolved.to_css_rgba()
                        # Non-color value resolved - use as-is if string
                        if isinstance(resolved, str):
                            return resolved
                # Resolver unavailable or not found - use default, log warning
                self.warnings.append(f"Unresolved color reference: {color}")
                return default
            if color.startswith("Gem."):
                # Gem property references - Phase 3 future work
                self.warnings.append(f"Unresolved color reference: {color}")
                return default
            return color

        return default

    def get_resolution_context(self) -> "ResolutionContext":
        """
        Get or create resolution context for tracking Gem resolution state.

        If no resolution_context is set, creates a new one with empty stack.
        This allows Gem rendering to work even when context not pre-configured.

        Returns:
            ResolutionContext for tracking resolution stack
        """
        if self.resolution_context is None:
            # Import here to avoid circular import
            from ..resolver.resolution_context import ResolutionContext
            self.resolution_context = ResolutionContext()
        return self.resolution_context

    def is_nav_target_available(self, target: str) -> bool:
        """
        Check if navigation target display is available.

        In single-file mode (available_displays is empty), all targets
        are assumed valid. In batch mode, only targets in the set are valid.

        Args:
            target: Display name to check

        Returns:
            True if target is available for linking
        """
        if not self.available_displays:
            # Single-file mode: assume all targets are valid
            return True
        return target in self.available_displays

    def add_missing_nav_target(self, target: str) -> None:
        """
        Record a missing navigation target for manifest reporting.

        Args:
            target: Display name that was not found
        """
        self.warnings.append(f"Missing navigation target: {target}")
