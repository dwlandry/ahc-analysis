"""
AHC Component Resolution Package.

Provides database access for resolving Gem definitions and SharedValue styles
from the AHC SQLite database.

Components:
- DatabaseSession: Context manager for database queries and zstd decompression
- SessionCache: Cache for resolved content during a single render session
- StyleResolver: Resolve GL.Library.* style references to concrete values

Usage:
    from ahc_parser.resolver import DatabaseSession, SessionCache, StyleResolver

    cache = SessionCache()

    with DatabaseSession("ahc_samples.db") as db:
        # Resolve a style reference
        resolver = StyleResolver(db, cache)
        color = resolver.resolve("GL.Library.S_VesselColor")
        if color:
            print(color.to_css_rgba())

        # Query raw files
        data = db.query_file("%REACTOR_VESSEL4.gc.ahc")
        if data:
            xml = db.decompress(data)
            cache.set_gem("Library.REACTOR_VESSEL4", xml)

Subsequent plans will add:
- GemResolver: Resolve Gem definitions with recursion protection
"""

from .cache import SessionCache
from .database import DatabaseSession
from .style_resolver import StyleResolver

__all__ = ["DatabaseSession", "SessionCache", "StyleResolver"]
