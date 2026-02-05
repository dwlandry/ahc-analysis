"""
Tests for directory-based resolution.

Tests DirectoryResolver, DirectoryGemResolver, and DirectoryStyleResolver
classes for resolving Gem definitions and style references from loose .ahc files.
"""

import pytest
from pathlib import Path

from src.ahc_parser.resolver import (
    DirectoryResolver,
    DirectoryGemResolver,
    DirectoryStyleResolver,
    SessionCache,
    ResolutionContext,
)
from src.ahc_parser.resolver.directory_resolver import (
    _definition_to_filename,
    _reference_to_filename,
)
from src.ahc_parser.converters.colors import ColorValue


class TestFilenameMapping:
    """Tests for filename mapping functions."""

    def test_definition_to_filename_simple(self):
        """Library.CD_Pipe -> Library_CD_Pipe"""
        assert _definition_to_filename("Library.CD_Pipe") == "Library_CD_Pipe"

    def test_definition_to_filename_with_underscores(self):
        """Jefferson_Library.Valve_NoControl_ -> Jefferson_Library_Valve_NoControl_"""
        result = _definition_to_filename("Jefferson_Library.Valve_NoControl_")
        assert result == "Jefferson_Library_Valve_NoControl_"

    def test_definition_to_filename_no_dot(self):
        """Handle definitions without dots."""
        assert _definition_to_filename("SomeGem") == "SomeGem"

    def test_definition_to_filename_multiple_dots(self):
        """Only replace first dot."""
        result = _definition_to_filename("Library.Sub.Gem")
        assert result == "Library_Sub.Gem"

    def test_reference_to_filename_standard(self):
        """GL.Library.S_PipeColor -> Library_S_PipeColor"""
        assert _reference_to_filename("GL.Library.S_PipeColor") == "Library_S_PipeColor"

    def test_reference_to_filename_no_gl_prefix(self):
        """Handle references without GL. prefix."""
        assert _reference_to_filename("Library.S_Color") == "Library_S_Color"

    def test_reference_to_filename_complex(self):
        """GL.Library.S_DispBackColor -> Library_S_DispBackColor"""
        result = _reference_to_filename("GL.Library.S_DispBackColor")
        assert result == "Library_S_DispBackColor"


class TestDirectoryResolver:
    """Tests for DirectoryResolver index building."""

    def test_builds_index_from_directory(self, tmp_path):
        """DirectoryResolver builds index of .gc.ahc and .sv.ahc files."""
        # Create test files
        (tmp_path / "Library_TestGem.gc.ahc").write_text("<GemClass/>")
        (tmp_path / "Library_S_TestColor.sv.ahc").write_text("<StandardValue/>")

        resolver = DirectoryResolver(tmp_path)

        assert resolver.gem_count == 1
        assert resolver.style_count == 1

    def test_get_gem_path_found(self, tmp_path):
        """get_gem_path returns Path for existing gem."""
        gem_file = tmp_path / "Library_TestGem.gc.ahc"
        gem_file.write_text("<GemClass/>")

        resolver = DirectoryResolver(tmp_path)
        path = resolver.get_gem_path("Library.TestGem")

        assert path == gem_file

    def test_get_gem_path_not_found(self, tmp_path):
        """get_gem_path returns None for missing gem."""
        resolver = DirectoryResolver(tmp_path)
        path = resolver.get_gem_path("Library.NonExistent")

        assert path is None

    def test_get_style_path_found(self, tmp_path):
        """get_style_path returns Path for existing style."""
        style_file = tmp_path / "Library_S_TestColor.sv.ahc"
        style_file.write_text("<StandardValue/>")

        resolver = DirectoryResolver(tmp_path)
        path = resolver.get_style_path("GL.Library.S_TestColor")

        assert path == style_file

    def test_get_style_path_not_found(self, tmp_path):
        """get_style_path returns None for missing style."""
        resolver = DirectoryResolver(tmp_path)
        path = resolver.get_style_path("GL.Library.S_NonExistent")

        assert path is None

    def test_case_insensitive_lookup(self, tmp_path):
        """Lookups should be case-insensitive."""
        gem_file = tmp_path / "Library_TestGem.gc.ahc"
        gem_file.write_text("<GemClass/>")

        resolver = DirectoryResolver(tmp_path)

        # Different cases should find the same file
        assert resolver.get_gem_path("Library.TestGem") == gem_file
        assert resolver.get_gem_path("library.testgem") == gem_file
        assert resolver.get_gem_path("LIBRARY.TESTGEM") == gem_file

    def test_index_built_lazily(self, tmp_path):
        """Index should not be built until first access."""
        resolver = DirectoryResolver(tmp_path)
        assert resolver._index_built is False

        _ = resolver.gem_count  # Triggers build
        assert resolver._index_built is True


class TestDirectoryGemResolver:
    """Tests for DirectoryGemResolver gem resolution."""

    def test_resolve_gem_from_file(self, tmp_path):
        """DirectoryGemResolver resolves gem from .gc.ahc file."""
        gem_xml = """<?xml version="1.0" encoding="utf-8"?>
<GemClass>
    <Width><Value>100000</Value></Width>
    <Height><Value>50000</Value></Height>
    <ContainedElements>
        <Rectangle Name="rect1">
            <Left><Value>0</Value></Left>
            <Top><Value>0</Value></Top>
            <Width><Value>100000</Value></Width>
            <Height><Value>50000</Value></Height>
        </Rectangle>
    </ContainedElements>
</GemClass>"""
        (tmp_path / "Library_TestGem.gc.ahc").write_text(gem_xml, encoding="utf-8")

        dir_resolver = DirectoryResolver(tmp_path)
        cache = SessionCache()
        gem_resolver = DirectoryGemResolver(dir_resolver, cache)

        ctx = ResolutionContext()
        result = gem_resolver.resolve("Library.TestGem", ctx)

        assert result is not None
        assert result.definition == "Library.TestGem"
        assert result.width == 100000
        assert result.height == 50000
        assert len(result.elements) == 1

    def test_resolve_gem_not_found(self, tmp_path):
        """DirectoryGemResolver returns None for missing gem."""
        dir_resolver = DirectoryResolver(tmp_path)
        cache = SessionCache()
        gem_resolver = DirectoryGemResolver(dir_resolver, cache)

        ctx = ResolutionContext()
        result = gem_resolver.resolve("Library.NonExistent", ctx)

        assert result is None

    def test_resolve_gem_cached(self, tmp_path):
        """DirectoryGemResolver uses cache for repeated lookups."""
        gem_xml = """<?xml version="1.0" encoding="utf-8"?>
<GemClass>
    <Width><Value>100000</Value></Width>
    <Height><Value>50000</Value></Height>
    <ContainedElements/>
</GemClass>"""
        gem_file = tmp_path / "Library_TestGem.gc.ahc"
        gem_file.write_text(gem_xml, encoding="utf-8")

        dir_resolver = DirectoryResolver(tmp_path)
        cache = SessionCache()
        gem_resolver = DirectoryGemResolver(dir_resolver, cache)

        # First resolve
        ctx1 = ResolutionContext()
        result1 = gem_resolver.resolve("Library.TestGem", ctx1)
        assert result1 is not None

        # Delete file - should still resolve from cache
        gem_file.unlink()

        ctx2 = ResolutionContext()
        result2 = gem_resolver.resolve("Library.TestGem", ctx2)
        assert result2 is not None
        assert result2.definition == result1.definition

    def test_resolve_gem_detects_cycle(self, tmp_path):
        """DirectoryGemResolver detects circular references."""
        gem_xml = """<?xml version="1.0" encoding="utf-8"?>
<GemClass>
    <Width><Value>100000</Value></Width>
    <Height><Value>50000</Value></Height>
    <ContainedElements/>
</GemClass>"""
        (tmp_path / "Library_TestGem.gc.ahc").write_text(gem_xml, encoding="utf-8")

        dir_resolver = DirectoryResolver(tmp_path)
        cache = SessionCache()
        gem_resolver = DirectoryGemResolver(dir_resolver, cache)

        # Create context with TestGem already in stack
        ctx = ResolutionContext(resolution_stack=["Library.TestGem"])
        result = gem_resolver.resolve("Library.TestGem", ctx)

        assert result is None
        assert len(ctx.warnings) > 0
        assert "Circular reference" in ctx.warnings[0]


class TestDirectoryStyleResolver:
    """Tests for DirectoryStyleResolver style resolution."""

    def test_resolve_style_color(self, tmp_path):
        """DirectoryStyleResolver resolves color from .sv.ahc file."""
        style_xml = """<?xml version="1.0" encoding="utf-8"?>
<StandardValue>
    <Value>
        <Value>
            <SolidColorBrush>
                <Color>#FF6B8DAF</Color>
            </SolidColorBrush>
        </Value>
    </Value>
</StandardValue>"""
        (tmp_path / "Library_S_TestColor.sv.ahc").write_text(style_xml, encoding="utf-8")

        dir_resolver = DirectoryResolver(tmp_path)
        cache = SessionCache()
        style_resolver = DirectoryStyleResolver(dir_resolver, cache)

        result = style_resolver.resolve("GL.Library.S_TestColor")

        assert result is not None
        assert isinstance(result, ColorValue)
        assert result.r == 107
        assert result.g == 141
        assert result.b == 175
        assert result.a == 255

    def test_resolve_style_integer(self, tmp_path):
        """DirectoryStyleResolver resolves integer value."""
        style_xml = """<?xml version="1.0" encoding="utf-8"?>
<StandardValue>
    <Value>
        <Value>42</Value>
    </Value>
</StandardValue>"""
        (tmp_path / "Library_S_TestInt.sv.ahc").write_text(style_xml, encoding="utf-8")

        dir_resolver = DirectoryResolver(tmp_path)
        cache = SessionCache()
        style_resolver = DirectoryStyleResolver(dir_resolver, cache)

        result = style_resolver.resolve("GL.Library.S_TestInt")

        assert result == 42
        assert isinstance(result, int)

    def test_resolve_style_string(self, tmp_path):
        """DirectoryStyleResolver resolves string value."""
        style_xml = """<?xml version="1.0" encoding="utf-8"?>
<StandardValue>
    <Value>
        <Value>some_value</Value>
    </Value>
</StandardValue>"""
        (tmp_path / "Library_S_TestStr.sv.ahc").write_text(style_xml, encoding="utf-8")

        dir_resolver = DirectoryResolver(tmp_path)
        cache = SessionCache()
        style_resolver = DirectoryStyleResolver(dir_resolver, cache)

        result = style_resolver.resolve("GL.Library.S_TestStr")

        assert result == "some_value"
        assert isinstance(result, str)

    def test_resolve_style_from_theme(self, tmp_path):
        """DirectoryStyleResolver falls back to theme values."""
        style_xml = """<?xml version="1.0" encoding="utf-8"?>
<StandardValue>
    <ThemeValues>
        <ThemeValue Theme="DB">
            <Value>
                <SolidColorBrush>
                    <Color>#FFE0E2EB</Color>
                </SolidColorBrush>
            </Value>
        </ThemeValue>
    </ThemeValues>
</StandardValue>"""
        (tmp_path / "Library_S_TestTheme.sv.ahc").write_text(style_xml, encoding="utf-8")

        dir_resolver = DirectoryResolver(tmp_path)
        cache = SessionCache()
        style_resolver = DirectoryStyleResolver(dir_resolver, cache)

        result = style_resolver.resolve("GL.Library.S_TestTheme")

        assert result is not None
        assert isinstance(result, ColorValue)
        assert result.r == 224
        assert result.g == 226
        assert result.b == 235

    def test_resolve_style_not_found(self, tmp_path):
        """DirectoryStyleResolver returns None for missing style."""
        dir_resolver = DirectoryResolver(tmp_path)
        cache = SessionCache()
        style_resolver = DirectoryStyleResolver(dir_resolver, cache)

        result = style_resolver.resolve("GL.Library.S_NonExistent")

        assert result is None

    def test_resolve_style_cached(self, tmp_path):
        """DirectoryStyleResolver uses cache for repeated lookups."""
        style_xml = """<?xml version="1.0" encoding="utf-8"?>
<StandardValue>
    <Value>
        <Value>
            <SolidColorBrush>
                <Color>#FF6B8DAF</Color>
            </SolidColorBrush>
        </Value>
    </Value>
</StandardValue>"""
        style_file = tmp_path / "Library_S_TestColor.sv.ahc"
        style_file.write_text(style_xml, encoding="utf-8")

        dir_resolver = DirectoryResolver(tmp_path)
        cache = SessionCache()
        style_resolver = DirectoryStyleResolver(dir_resolver, cache)

        # First resolve
        result1 = style_resolver.resolve("GL.Library.S_TestColor")
        assert result1 is not None

        # Delete file - should still resolve from cache
        style_file.unlink()

        result2 = style_resolver.resolve("GL.Library.S_TestColor")
        assert result2 is not None


class TestJeffersonExportIntegration:
    """Integration tests using real Jefferson export data."""

    @pytest.fixture
    def jefferson_dir(self):
        """Get Jefferson export directory if available."""
        path = Path("samples/Jefferson-FullExport")
        if not path.exists():
            pytest.skip("Jefferson-FullExport not available")
        return path

    def test_index_jefferson_export(self, jefferson_dir):
        """DirectoryResolver indexes all files in Jefferson export."""
        resolver = DirectoryResolver(jefferson_dir)

        # Should have 589 gems and 1247 styles per research
        assert resolver.gem_count >= 580  # Allow some tolerance
        assert resolver.style_count >= 1200

    def test_resolve_s_pipecolor(self, jefferson_dir):
        """Resolve GL.Library.S_PipeColor from Jefferson export."""
        dir_resolver = DirectoryResolver(jefferson_dir)
        cache = SessionCache()
        style_resolver = DirectoryStyleResolver(dir_resolver, cache)

        color = style_resolver.resolve("GL.Library.S_PipeColor")

        assert color is not None
        assert isinstance(color, ColorValue)
        # Expected: #FF6B8DAF
        assert color.r == 107
        assert color.g == 141
        assert color.b == 175

    def test_resolve_gem_definition(self, jefferson_dir):
        """Resolve a gem definition from Jefferson export."""
        dir_resolver = DirectoryResolver(jefferson_dir)
        cache = SessionCache()
        gem_resolver = DirectoryGemResolver(dir_resolver, cache)

        # Jefferson_Library_AI_.gc.ahc should exist
        ctx = ResolutionContext()
        result = gem_resolver.resolve("Jefferson_Library.AI_", ctx)

        assert result is not None
        assert result.definition == "Jefferson_Library.AI_"
        assert result.width > 0
        assert result.height > 0
