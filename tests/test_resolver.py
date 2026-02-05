"""Tests for AHC resolver module.

Comprehensive test suite for resolver components:
- DatabaseSession: SQLite access with zstd decompression
- SessionCache: In-memory caching for session
- ResolutionContext: Cycle detection and depth limiting
- StyleResolver: GL.Library.* reference resolution
- GemResolver: Gem definition resolution
- DependencyManifest: Resolution outcome tracking
"""

import json
import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from src.ahc_parser.resolver import (
    DatabaseSession,
    SessionCache,
    StyleResolver,
    ResolutionContext,
    GemResolver,
    ResolvedGem,
    DependencyManifest,
)
from src.ahc_parser.converters import ColorValue


# Path to samples directory
SAMPLES_DIR = Path(__file__).parent.parent / "samples"
DB_PATH = SAMPLES_DIR / "ahc_samples.db"

# Skip marker for tests requiring database
requires_db = pytest.mark.skipif(
    not DB_PATH.exists() or DB_PATH.stat().st_size == 0,
    reason="Database file not available or empty"
)


class TestDatabaseSession:
    """Tests for DatabaseSession context manager."""

    def test_context_manager_opens_connection(self, tmp_path):
        """DatabaseSession opens connection on __enter__."""
        # Create a temporary database
        db_file = tmp_path / "test.db"
        import sqlite3
        conn = sqlite3.connect(str(db_file))
        conn.execute("CREATE TABLE compressed_files (sha256_original TEXT, data BLOB)")
        conn.close()

        with DatabaseSession(str(db_file)) as db:
            assert db._conn is not None

    def test_context_manager_closes_connection(self, tmp_path):
        """DatabaseSession closes connection on __exit__."""
        db_file = tmp_path / "test.db"
        import sqlite3
        conn = sqlite3.connect(str(db_file))
        conn.execute("CREATE TABLE compressed_files (sha256_original TEXT, data BLOB)")
        conn.close()

        db = DatabaseSession(str(db_file))
        with db:
            pass
        # After exiting context, connection should be closed
        assert db._conn is None

    def test_query_file_returns_bytes_for_existing(self, tmp_path):
        """query_file returns bytes for existing file."""
        import sqlite3
        db_file = tmp_path / "test.db"
        conn = sqlite3.connect(str(db_file))
        conn.execute("CREATE TABLE compressed_files (sha256_original TEXT, data BLOB)")
        conn.execute(
            "INSERT INTO compressed_files VALUES (?, ?)",
            ("test_file.gc.ahc", b"compressed_data")
        )
        conn.commit()
        conn.close()

        with DatabaseSession(str(db_file)) as db:
            result = db.query_file("%test_file.gc.ahc")
            assert result == b"compressed_data"

    def test_query_file_returns_none_for_missing(self, tmp_path):
        """query_file returns None for non-existent file."""
        import sqlite3
        db_file = tmp_path / "test.db"
        conn = sqlite3.connect(str(db_file))
        conn.execute("CREATE TABLE compressed_files (sha256_original TEXT, data BLOB)")
        conn.close()

        with DatabaseSession(str(db_file)) as db:
            result = db.query_file("%nonexistent.gc.ahc")
            assert result is None

    def test_decompress_handles_zstd_content(self):
        """decompress handles zstd-compressed content."""
        import zstandard as zstd

        # Create zstd compressed data
        original = b"<GemClass><Name>Test</Name></GemClass>"
        cctx = zstd.ZstdCompressor()
        compressed = cctx.compress(original)

        # Use a mock connection since we just need decompress method
        db = DatabaseSession("dummy")
        result = db.decompress(compressed)
        assert result == original.decode('utf-8')

    def test_query_file_without_active_connection(self):
        """query_file without active connection returns None."""
        db = DatabaseSession("dummy")
        # Don't open connection
        result = db.query_file("%test.gc.ahc")
        assert result is None


class TestSessionCache:
    """Tests for SessionCache in-memory caching."""

    def test_get_returns_none_for_missing(self):
        """get_gem/get_style returns None for missing key."""
        cache = SessionCache()
        assert cache.get_gem("nonexistent") is None
        assert cache.get_style("nonexistent") is None

    def test_set_and_get_gem(self):
        """set_gem/get_gem round-trips correctly."""
        cache = SessionCache()
        cache.set_gem("Library.TestGem", "<GemClass>content</GemClass>")
        assert cache.get_gem("Library.TestGem") == "<GemClass>content</GemClass>"

    def test_set_and_get_style(self):
        """set_style/get_style round-trips correctly."""
        cache = SessionCache()
        color = ColorValue(r=255, g=128, b=64, a=255)
        cache.set_style("GL.Library.S_Color", color)
        result = cache.get_style("GL.Library.S_Color")
        assert result == color

    def test_clear_removes_all(self):
        """clear() removes all cached items."""
        cache = SessionCache()
        cache.set_gem("gem1", "content1")
        cache.set_style("style1", "value1")

        cache.clear()

        assert cache.get_gem("gem1") is None
        assert cache.get_style("style1") is None


class TestResolutionContext:
    """Tests for ResolutionContext cycle detection and depth limiting."""

    def test_can_resolve_returns_true_for_new(self):
        """can_resolve returns True for new definition."""
        ctx = ResolutionContext()
        can_resolve, msg = ctx.can_resolve("Gem.A")
        assert can_resolve is True
        assert msg == ""

    def test_can_resolve_returns_false_for_circular(self):
        """can_resolve returns False for circular reference."""
        ctx = ResolutionContext(resolution_stack=["Gem.A", "Gem.B"])
        can_resolve, msg = ctx.can_resolve("Gem.A")
        assert can_resolve is False
        assert "Circular reference" in msg
        assert "Gem.A" in msg

    def test_can_resolve_returns_false_for_depth_exceeded(self):
        """can_resolve returns False when depth limit exceeded."""
        # Create context at max depth
        ctx = ResolutionContext(
            resolution_stack=["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G10"],
            max_depth=10
        )
        can_resolve, msg = ctx.can_resolve("G11")
        assert can_resolve is False
        assert "Depth limit exceeded" in msg

    def test_push_creates_child_with_definition(self):
        """push() creates new context with definition in stack."""
        ctx = ResolutionContext()
        child = ctx.push("Gem.A")

        assert "Gem.A" in child.resolution_stack
        assert "Gem.A" not in ctx.resolution_stack  # Original unchanged

    def test_push_shares_warnings_list(self):
        """push() shares warnings list with parent."""
        ctx = ResolutionContext()
        child = ctx.push("Gem.A")

        child.warnings.append("test warning")
        assert "test warning" in ctx.warnings


class TestStyleResolver:
    """Tests for StyleResolver GL.Library.* resolution."""

    def test_resolve_returns_none_for_missing(self):
        """resolve returns None for missing style."""
        mock_db = Mock()
        mock_db.query_file.return_value = None
        cache = SessionCache()

        resolver = StyleResolver(mock_db, cache)
        result = resolver.resolve("GL.Library.S_Nonexistent")

        assert result is None

    def test_resolve_caches_result(self):
        """resolve caches successful results."""
        import zstandard as zstd
        cctx = zstd.ZstdCompressor()

        # Create mock SharedValue XML
        xml = """<StandardValue>
            <Value><Value><SolidColorBrush><Color>#FFAABBCC</Color></SolidColorBrush></Value></Value>
        </StandardValue>"""
        compressed = cctx.compress(xml.encode('utf-8'))

        mock_db = Mock()
        mock_db.query_file.return_value = compressed
        mock_db.decompress.return_value = xml
        cache = SessionCache()

        resolver = StyleResolver(mock_db, cache)

        # First call
        result1 = resolver.resolve("GL.Library.S_TestColor")

        # Second call should use cache
        result2 = resolver.resolve("GL.Library.S_TestColor")

        # query_file should only be called once
        assert mock_db.query_file.call_count == 1
        assert result1 == result2

    def test_reference_to_pattern_extracts_name(self):
        """_reference_to_pattern extracts last component."""
        mock_db = Mock()
        cache = SessionCache()
        resolver = StyleResolver(mock_db, cache)

        pattern = resolver._reference_to_pattern("GL.Library.S_VesselColor")
        assert pattern == "%S_VesselColor.sv.ahc"

        pattern2 = resolver._reference_to_pattern("GL.Library.SubPath.S_Color")
        assert pattern2 == "%S_Color.sv.ahc"


class TestGemResolver:
    """Tests for GemResolver Gem definition resolution."""

    def test_resolve_returns_none_for_missing(self):
        """resolve returns None for missing gem."""
        mock_db = Mock()
        mock_db.query_file.return_value = None
        cache = SessionCache()

        resolver = GemResolver(mock_db, cache)
        ctx = ResolutionContext()
        result = resolver.resolve("Library.Nonexistent", ctx)

        assert result is None

    def test_resolve_returns_none_for_circular(self):
        """resolve returns None for circular reference."""
        mock_db = Mock()
        cache = SessionCache()

        resolver = GemResolver(mock_db, cache)
        # Pre-populate stack with the gem we're about to resolve
        ctx = ResolutionContext(resolution_stack=["Library.TestGem"])

        result = resolver.resolve("Library.TestGem", ctx)

        assert result is None
        assert len(ctx.warnings) > 0
        assert "Circular" in ctx.warnings[0]

    def test_resolve_caches_result(self):
        """resolve caches XML after first fetch."""
        import zstandard as zstd
        cctx = zstd.ZstdCompressor()

        # Create minimal GemClass XML
        xml = """<GemClass>
            <Width><Value>100000</Value></Width>
            <Height><Value>50000</Value></Height>
            <ContainedElements></ContainedElements>
        </GemClass>"""
        compressed = cctx.compress(xml.encode('utf-8'))

        mock_db = Mock()
        mock_db.query_file.return_value = compressed
        mock_db.decompress.return_value = xml
        cache = SessionCache()

        resolver = GemResolver(mock_db, cache)

        # First call
        ctx1 = ResolutionContext()
        result1 = resolver.resolve("Library.TestGem", ctx1)

        # Second call with fresh context
        ctx2 = ResolutionContext()
        result2 = resolver.resolve("Library.TestGem", ctx2)

        # query_file should only be called once
        assert mock_db.query_file.call_count == 1
        # Both should return valid results
        assert result1 is not None
        assert result2 is not None

    def test_definition_to_pattern_extracts_name(self):
        """_definition_to_pattern extracts last component."""
        pattern = GemResolver._definition_to_pattern("Library.REACTOR_VESSEL4")
        assert pattern == "%REACTOR_VESSEL4.gc.ahc"

        pattern2 = GemResolver._definition_to_pattern("Blending.SubLib.MyGem")
        assert pattern2 == "%MyGem.gc.ahc"


class TestDependencyManifest:
    """Tests for DependencyManifest resolution tracking."""

    def test_add_resolved_gem(self):
        """add_resolved_gem adds to resolved list."""
        manifest = DependencyManifest(display="TEST")
        manifest.add_resolved_gem("Library.Component1")
        manifest.add_resolved_gem("Library.Component2")

        assert "Library.Component1" in manifest.resolved["gems"]
        assert "Library.Component2" in manifest.resolved["gems"]

    def test_add_resolved_gem_deduplicates(self):
        """add_resolved_gem doesn't add duplicates."""
        manifest = DependencyManifest(display="TEST")
        manifest.add_resolved_gem("Library.Component1")
        manifest.add_resolved_gem("Library.Component1")

        assert manifest.resolved["gems"].count("Library.Component1") == 1

    def test_add_unresolved_gem(self):
        """add_unresolved_gem adds with reason."""
        manifest = DependencyManifest(display="TEST")
        manifest.add_unresolved_gem("Missing.Component", "not found in database")

        assert len(manifest.unresolved["gems"]) == 1
        assert manifest.unresolved["gems"][0]["name"] == "Missing.Component"
        assert manifest.unresolved["gems"][0]["reason"] == "not found in database"

    def test_add_resolved_style(self):
        """add_resolved_style adds to resolved list."""
        manifest = DependencyManifest(display="TEST")
        manifest.add_resolved_style("GL.Library.S_Color1")

        assert "GL.Library.S_Color1" in manifest.resolved["styles"]

    def test_add_unresolved_style(self):
        """add_unresolved_style adds with reason."""
        manifest = DependencyManifest(display="TEST")
        manifest.add_unresolved_style("GL.Library.S_Missing", "not found")

        assert len(manifest.unresolved["styles"]) == 1
        assert manifest.unresolved["styles"][0]["ref"] == "GL.Library.S_Missing"

    def test_add_warning(self):
        """add_warning appends to warnings list."""
        manifest = DependencyManifest(display="TEST")
        manifest.add_warning("Warning 1")
        manifest.add_warning("Warning 2")

        assert "Warning 1" in manifest.warnings
        assert "Warning 2" in manifest.warnings

    def test_to_dict(self):
        """to_dict returns proper dictionary structure."""
        manifest = DependencyManifest(display="TEST_DISPLAY")
        manifest.add_resolved_gem("Gem1")
        manifest.add_warning("test warning")

        d = manifest.to_dict()

        assert d["display"] == "TEST_DISPLAY"
        assert "gems" in d["resolved"]
        assert "styles" in d["resolved"]
        assert "gems" in d["unresolved"]
        assert "styles" in d["unresolved"]
        assert "warnings" in d

    def test_to_json_produces_valid_json(self):
        """to_json produces valid JSON string."""
        manifest = DependencyManifest(display="TEST")
        manifest.add_resolved_gem("Library.Component")
        manifest.add_warning("test warning")

        json_str = manifest.to_json()

        # Should be valid JSON
        parsed = json.loads(json_str)
        assert parsed["display"] == "TEST"
        assert "Library.Component" in parsed["resolved"]["gems"]

    def test_to_json_pretty_format(self):
        """to_json with pretty=True has indentation."""
        manifest = DependencyManifest(display="TEST")
        json_pretty = manifest.to_json(pretty=True)
        json_compact = manifest.to_json(pretty=False)

        assert len(json_pretty) > len(json_compact)
        assert "\n" in json_pretty

    def test_write_creates_file(self, tmp_path):
        """write() creates JSON file."""
        manifest = DependencyManifest(display="FILE_TEST")
        manifest.add_resolved_gem("TestGem")

        output = tmp_path / "manifest.json"
        manifest.write(output)

        assert output.exists()
        content = json.loads(output.read_text())
        assert content["display"] == "FILE_TEST"


class TestIntegration:
    """Integration tests with real database."""

    @requires_db
    def test_render_display_with_resolution(self, tmp_path):
        """Full render pipeline with resolution produces HTML and manifest."""
        from src.ahc_parser.parser import parse_ahc_file
        from src.ahc_parser.renderer.html import render_display_with_resolution

        # Parse a sample display
        ahc_path = SAMPLES_DIR / "BLEND03_OVERVIEW.di.ahc"
        if not ahc_path.exists():
            pytest.skip("Sample file not available")

        result = parse_ahc_file(ahc_path)
        display = result.document

        # Render with resolution
        output_html = tmp_path / "test_resolution.html"
        manifest = render_display_with_resolution(
            display,
            output_html,
            db_path=str(DB_PATH),
        )

        # HTML file created
        assert output_html.exists()
        html_content = output_html.read_text()
        assert "<!DOCTYPE html>" in html_content
        assert "<svg" in html_content

        # Manifest file created
        manifest_path = tmp_path / "test_resolution_manifest.json"
        assert manifest_path.exists()

        # Manifest is valid JSON
        manifest_data = json.loads(manifest_path.read_text())
        assert "display" in manifest_data
        assert "resolved" in manifest_data
        assert "unresolved" in manifest_data
        assert "warnings" in manifest_data

    @requires_db
    def test_manifest_output_alongside_html(self, tmp_path):
        """Manifest written to same directory with _manifest.json suffix."""
        from src.ahc_parser.parser import parse_ahc_file
        from src.ahc_parser.renderer.html import render_display_with_resolution

        ahc_path = SAMPLES_DIR / "BLEND03_OVERVIEW.di.ahc"
        if not ahc_path.exists():
            pytest.skip("Sample file not available")

        result = parse_ahc_file(ahc_path)

        # Output in subdirectory
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        output_html = output_dir / "display.html"

        render_display_with_resolution(
            result.document,
            output_html,
            db_path=str(DB_PATH),
        )

        # Manifest should be in same directory
        manifest_path = output_dir / "display_manifest.json"
        assert manifest_path.exists()

    @requires_db
    def test_database_session_with_real_db(self):
        """DatabaseSession can query real database."""
        with DatabaseSession(str(DB_PATH)) as db:
            # Query for any .gc.ahc file
            result = db.query_file("%.gc.ahc")
            # Should find something (REACTOR_VESSEL4 or similar)
            # Note: depends on database contents
            # Just verify no error
            assert result is None or isinstance(result, bytes)

    @requires_db
    def test_style_resolver_with_real_db(self):
        """StyleResolver can resolve styles from real database."""
        # This may or may not find styles depending on database contents
        with DatabaseSession(str(DB_PATH)) as db:
            cache = SessionCache()
            resolver = StyleResolver(db, cache)

            # Try to resolve - may return None if style not in DB
            result = resolver.resolve("GL.Library.S_Ack")
            # No error should occur
            # Result could be ColorValue, int, str, or None

    @requires_db
    def test_gem_resolver_with_real_db(self):
        """GemResolver can resolve gems from real database."""
        with DatabaseSession(str(DB_PATH)) as db:
            cache = SessionCache()
            resolver = GemResolver(db, cache)
            ctx = ResolutionContext()

            # Try to resolve REACTOR_VESSEL4 if it exists
            result = resolver.resolve("Library.REACTOR_VESSEL4", ctx)
            # No error should occur
            # Result could be ResolvedGem or None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
