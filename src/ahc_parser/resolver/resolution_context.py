"""
Resolution context for tracking Gem resolution state.

Provides cycle detection and depth limiting during recursive Gem resolution
to prevent infinite loops and stack overflows.
"""

from dataclasses import dataclass, field
from typing import List, Tuple


@dataclass
class ResolutionContext:
    """
    Context for tracking resolution state during Gem resolution.

    Tracks the current resolution stack to detect circular references
    and limits nesting depth to prevent stack overflows.

    Example:
        ctx = ResolutionContext()
        ok, msg = ctx.can_resolve("Gem.A")  # (True, "")
        ctx2 = ctx.push("Gem.A")
        ok, msg = ctx2.can_resolve("Gem.A")  # (False, "Circular reference: Gem.A -> Gem.A")
    """
    resolution_stack: List[str] = field(default_factory=list)
    max_depth: int = 10
    warnings: List[str] = field(default_factory=list)

    def can_resolve(self, definition: str) -> Tuple[bool, str]:
        """
        Check if a definition can be resolved in the current context.

        Args:
            definition: Gem definition string to check

        Returns:
            Tuple of (can_resolve, error_message)
            - (True, "") if resolution can proceed
            - (False, "Circular reference: ...") if definition already in stack
            - (False, "Depth limit exceeded at ...") if depth >= max_depth
        """
        if definition in self.resolution_stack:
            path = " -> ".join(self.resolution_stack + [definition])
            return (False, f"Circular reference: {path}")

        if len(self.resolution_stack) >= self.max_depth:
            return (False, f"Depth limit exceeded at {definition}")

        return (True, "")

    def push(self, definition: str) -> "ResolutionContext":
        """
        Create a new context with the definition added to the stack.

        The new context shares the same warnings list (mutations propagate)
        and retains the same max_depth setting.

        Args:
            definition: Definition being resolved

        Returns:
            New ResolutionContext with updated stack
        """
        return ResolutionContext(
            resolution_stack=self.resolution_stack + [definition],
            max_depth=self.max_depth,
            warnings=self.warnings  # Share same list
        )
