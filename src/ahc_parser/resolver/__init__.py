"""
AHC Component Resolution Package.

Provides database access for resolving Gem definitions and SharedValue styles
from the AHC SQLite database.

Components:
- DatabaseSession: Context manager for database queries and zstd decompression
- SessionCache: Cache for resolved content during a single render session
- StyleResolver: Resolve GL.Library.* style references to concrete values
- ResolutionContext: Track resolution stack for cycle/depth protection
- GemResolver: Resolve Gem definitions to element lists
- ResolvedGem: Result of gem resolution with elements and dimensions

Usage:
    from ahc_parser.resolver import (
        DatabaseSession, SessionCache, StyleResolver,
        GemResolver, ResolvedGem, ResolutionContext
    )

    cache = SessionCache()

    with DatabaseSession("ahc_samples.db") as db:
        # Resolve a style reference
        style_resolver = StyleResolver(db, cache)
        color = style_resolver.resolve("GL.Library.S_VesselColor")
        if color:
            print(color.to_css_rgba())

        # Resolve a Gem definition
        gem_resolver = GemResolver(db, cache)
        ctx = ResolutionContext()
        result = gem_resolver.resolve("Library.REACTOR_VESSEL4", ctx)
        if result:
            for elem in result.elements:
                print(elem.name)
"""

from .cache import SessionCache
from .database import DatabaseSession
from .gem_resolver import GemResolver, ResolvedGem
from .manifest import DependencyManifest
from .resolution_context import ResolutionContext
from .style_resolver import StyleResolver

__all__ = [
    "DatabaseSession",
    "SessionCache",
    "StyleResolver",
    "ResolutionContext",
    "GemResolver",
    "ResolvedGem",
    "DependencyManifest",
]
