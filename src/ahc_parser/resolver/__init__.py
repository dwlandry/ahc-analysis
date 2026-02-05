"""
AHC Component Resolution Package.

Provides database and directory-based resolution for Gem definitions and SharedValue
styles. Includes manifest generation for tracking resolved and unresolved dependencies
during rendering.

Components:
- DatabaseSession: Context manager for database queries and zstd decompression
- SessionCache: Cache for resolved content during a single render session
- StyleResolver: Resolve GL.Library.* style references from database
- ResolutionContext: Track resolution stack for cycle/depth protection
- GemResolver: Resolve Gem definitions from database
- ResolvedGem: Result of gem resolution with elements and dimensions
- DependencyManifest: Track and export resolution outcomes as JSON
- DirectoryResolver: Build filename index from loose .ahc export directories
- DirectoryGemResolver: Resolve Gem definitions from .gc.ahc files
- DirectoryStyleResolver: Resolve style references from .sv.ahc files

Usage (database):
    from ahc_parser.resolver import (
        DatabaseSession, SessionCache, StyleResolver,
        GemResolver, ResolvedGem, ResolutionContext,
        DependencyManifest
    )

    cache = SessionCache()
    manifest = DependencyManifest(display="MyDisplay")

    with DatabaseSession("ahc_samples.db") as db:
        # Resolve a style reference
        style_resolver = StyleResolver(db, cache)
        color = style_resolver.resolve("GL.Library.S_VesselColor")
        if color:
            print(color.to_css_rgba())
            manifest.add_resolved_style("GL.Library.S_VesselColor")

        # Resolve a Gem definition
        gem_resolver = GemResolver(db, cache)
        ctx = ResolutionContext()
        result = gem_resolver.resolve("Library.REACTOR_VESSEL4", ctx)
        if result:
            manifest.add_resolved_gem("Library.REACTOR_VESSEL4")
        else:
            manifest.add_unresolved_gem("Library.REACTOR_VESSEL4", "not found")

    # Export manifest
    manifest.write("output/manifest.json")

Usage (directory):
    from pathlib import Path
    from ahc_parser.resolver import (
        DirectoryResolver, DirectoryGemResolver, DirectoryStyleResolver,
        SessionCache, ResolutionContext
    )

    dir_resolver = DirectoryResolver(Path('samples/Jefferson-FullExport'))
    cache = SessionCache()

    # Resolve a style from .sv.ahc file
    style_resolver = DirectoryStyleResolver(dir_resolver, cache)
    color = style_resolver.resolve("GL.Library.S_PipeColor")

    # Resolve a gem from .gc.ahc file
    gem_resolver = DirectoryGemResolver(dir_resolver, cache)
    ctx = ResolutionContext()
    result = gem_resolver.resolve("Jefferson_Library.Valve_NoControl_", ctx)
"""

from .cache import SessionCache
from .database import DatabaseSession
from .directory_resolver import (
    DirectoryGemResolver,
    DirectoryResolver,
    DirectoryStyleResolver,
)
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
    "DirectoryResolver",
    "DirectoryGemResolver",
    "DirectoryStyleResolver",
]
