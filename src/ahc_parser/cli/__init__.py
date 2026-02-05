"""CLI module for AHC parser.

Contains navigation link extraction and command-line interface utilities.
"""

# Note: Don't import main.py at package load time to avoid circular imports.
# The parser imports cli.navigation, and main.py imports the parser.
# Use lazy import or direct import of ahc2html where needed.

__all__ = ["ahc2html"]


def __getattr__(name):
    """Lazy import to avoid circular dependency."""
    if name == "ahc2html":
        from .main import ahc2html
        return ahc2html
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
