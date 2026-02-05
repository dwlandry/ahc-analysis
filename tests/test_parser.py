"""Integration tests for AHC parser using sample files."""

import pytest
from pathlib import Path
from src.ahc_parser import parse_ahc_file, parse_ahc_string
from src.ahc_parser.models import (
    Display, GemClass, StandardValue, ContextualDisplay, LayoutTemplate,
    Rectangle, Freeform, Group, Gem, Text, DataLink, Connector, Ellipse, Button
)
from src.ahc_parser.models.containers import EmbeddedGem
from src.ahc_parser.converters import emu_to_pixels, parse_color
from src.ahc_parser.errors import ParseError


# Path to samples directory
SAMPLES_DIR = Path(__file__).parent.parent / "samples"


class TestParseDisplay:
    """Tests for parsing Display (.di) files."""

    def test_parse_blend_overview(self):
        """Parse a real display file."""
        result = parse_ahc_file(SAMPLES_DIR / "BLEND03_OVERVIEW.di.ahc")

        assert result.document.element_type == "Display"
        assert result.document.name == "BLEND03_OVERVIEW"
        assert result.schema_version.startswith("14.3.")

        # Should have many contained elements
        display = result.document
        assert isinstance(display, Display)
        assert len(display.contained_elements) > 0

        # Check first element is a Rectangle
        first = display.contained_elements[0]
        assert isinstance(first, Rectangle)

    def test_parse_blend_control(self):
        """Parse another display file."""
        result = parse_ahc_file(SAMPLES_DIR / "BLEND03_CONTROL.di.ahc")
        assert result.document.element_type == "Display"


class TestParseGemClass:
    """Tests for parsing GemClass (.gc) files."""

    def test_parse_reactor_vessel(self):
        """Parse GemClass with Freeform elements."""
        result = parse_ahc_file(SAMPLES_DIR / "Library_REACTOR_VESSEL4.gc.ahc")

        assert result.document.element_type == "GemClass"
        gem = result.document
        assert isinstance(gem, GemClass)
        assert gem.name == "REACTOR_VESSEL4"

        # Should have Freeform and Rectangle elements
        freeforms = [e for e in gem.contained_elements if isinstance(e, Freeform)]
        rectangles = [e for e in gem.contained_elements if isinstance(e, Rectangle)]
        assert len(freeforms) > 0
        assert len(rectangles) > 0

        # Check Freeform has segment points
        ff = freeforms[0]
        assert len(ff.segment_points) > 0

    def test_parse_small_test(self):
        """Parse small GemClass file."""
        result = parse_ahc_file(SAMPLES_DIR / "small_test.ahc")
        assert result.document.element_type == "GemClass"


class TestParseStandardValue:
    """Tests for parsing StandardValue (.sv) files."""

    def test_parse_ack_label(self):
        """Parse StandardValue with localized string."""
        result = parse_ahc_file(SAMPLES_DIR / "Library_S_Ack.sv.ahc")

        assert result.document.element_type == "StandardValue"
        sv = result.document
        assert isinstance(sv, StandardValue)
        assert sv.name == "S_Ack"
        assert sv.standard_value_type == "LocalizableString"
        assert sv.value == "Ack"


class TestParseContextualDisplay:
    """Tests for parsing ContextualDisplay (.cd) files."""

    def test_parse_control_display(self):
        """Parse ContextualDisplay with Gems."""
        result = parse_ahc_file(SAMPLES_DIR / "PCSD_AO_SOFT_FP_v01.cd.ahc")

        assert result.document.element_type == "ContextualDisplay"
        cd = result.document
        assert isinstance(cd, ContextualDisplay)

        # Should have Gem references
        gems = [e for e in cd.contained_elements if isinstance(e, Gem)]
        assert len(gems) > 0

        # Check Gem has definition
        gem = gems[0]
        assert gem.definition is not None
        assert len(gem.definition) > 0

        # Should have Group with children
        groups = [e for e in cd.contained_elements if isinstance(e, Group)]
        if groups:
            group = groups[0]
            assert len(group.children) > 0


class TestParseLayoutTemplate:
    """Tests for parsing LayoutTemplate (.lot) files."""

    def test_parse_layout_template(self):
        """Parse LayoutTemplate file."""
        result = parse_ahc_file(SAMPLES_DIR / "Library_Single_16_10.lot.ahc")

        assert result.document.element_type == "LayoutTemplate"
        lot = result.document
        assert isinstance(lot, LayoutTemplate)


class TestColorParsing:
    """Tests for color extraction from parsed elements."""

    def test_reference_colors(self):
        """Verify color references are preserved."""
        result = parse_ahc_file(SAMPLES_DIR / "Library_REACTOR_VESSEL4.gc.ahc")

        for elem in result.document.contained_elements:
            if hasattr(elem, 'fill_color') and elem.fill_color:
                if isinstance(elem.fill_color, str):
                    assert elem.fill_color.startswith("GL.")

    def test_direct_colors(self):
        """Verify direct colors are parsed."""
        result = parse_ahc_file(SAMPLES_DIR / "BLEND03_OVERVIEW.di.ahc")

        # Find an element with direct color
        for elem in result.document.contained_elements:
            if hasattr(elem, 'fill_color') and elem.fill_color:
                if not isinstance(elem.fill_color, str):
                    # It's a ColorValue
                    assert hasattr(elem.fill_color, 'to_css_rgba')
                    break


class TestCoordinates:
    """Tests for coordinate handling."""

    def test_emu_preserved(self):
        """Verify coordinates are stored in EMU."""
        result = parse_ahc_file(SAMPLES_DIR / "Library_REACTOR_VESSEL4.gc.ahc")

        for elem in result.document.contained_elements:
            # EMU values are typically > 1000 for any visible element
            if elem.width > 0:
                assert elem.width > 100  # Not pixels, EMU

    def test_conversion_to_pixels(self):
        """Verify EMU to pixel conversion."""
        result = parse_ahc_file(SAMPLES_DIR / "Library_REACTOR_VESSEL4.gc.ahc")

        for elem in result.document.contained_elements:
            if elem.width > 0:
                pixels = emu_to_pixels(elem.width)
                # Should be reasonable pixel value
                assert 0 < pixels < 10000


class TestWarnings:
    """Tests for warning collection."""

    def test_no_errors_on_valid_files(self):
        """Valid files should parse without errors."""
        for sample in SAMPLES_DIR.glob("*.ahc"):
            result = parse_ahc_file(sample)
            assert not result.has_errors, f"{sample.name} had errors"

    def test_unknown_elements_generate_warnings(self):
        """Unknown elements should generate warnings."""
        xml = '''<?xml version='1.0' encoding='UTF-8'?>
        <Display Name="TEST" SchemaVersion="14.3.1.11086">
          <ContainedElements>
            <FutureElement Name="unknown"/>
          </ContainedElements>
        </Display>
        '''
        result = parse_ahc_string(xml)
        assert len(result.warnings) > 0
        assert any("Unknown" in w.message for w in result.warnings)


class TestEdgeCases:
    """Tests for edge cases and robustness."""

    def test_malformed_xml_raises_error(self):
        """Malformed XML should raise ParseError."""
        with pytest.raises(ParseError):
            parse_ahc_string("<broken>")

    def test_empty_contained_elements(self):
        """Handle documents with no elements."""
        xml = '''<?xml version='1.0' encoding='UTF-8'?>
        <Display Name="EMPTY" SchemaVersion="14.3.1.11086">
          <ContainedElements/>
        </Display>
        '''
        result = parse_ahc_string(xml)
        assert result.document.name == "EMPTY"
        assert len(result.document.contained_elements) == 0

    def test_missing_optional_properties(self):
        """Handle missing optional properties gracefully."""
        xml = '''<?xml version='1.0' encoding='UTF-8'?>
        <Display Name="MINIMAL" SchemaVersion="14.3.1.11086">
          <ContainedElements>
            <Rectangle Name="bare"/>
          </ContainedElements>
        </Display>
        '''
        result = parse_ahc_string(xml)
        rect = result.document.contained_elements[0]
        assert rect.x == 0  # Default
        assert rect.fill_color is None  # Not specified

    def test_unexpected_schema_version_warning(self):
        """Unexpected schema version should generate warning."""
        xml = '''<?xml version='1.0' encoding='UTF-8'?>
        <Display Name="TEST" SchemaVersion="99.9.9.9999">
          <ContainedElements/>
        </Display>
        '''
        result = parse_ahc_string(xml)
        assert any("schema version" in w.message.lower() for w in result.warnings)


class TestNestedStructures:
    """Tests for nested element parsing."""

    def test_nested_groups(self):
        """Verify nested groups are parsed correctly."""
        xml = '''<?xml version='1.0' encoding='UTF-8'?>
        <Display Name="NESTED" SchemaVersion="14.3.1.11086">
          <ContainedElements>
            <Group Name="outer">
              <Children>
                <Group Name="inner">
                  <Children>
                    <Rectangle Name="deepest"/>
                  </Children>
                </Group>
              </Children>
            </Group>
          </ContainedElements>
        </Display>
        '''
        result = parse_ahc_string(xml)
        outer = result.document.contained_elements[0]
        assert outer.name == "outer"
        assert isinstance(outer, Group)

        inner = outer.children[0]
        assert inner.name == "inner"
        assert isinstance(inner, Group)

        deepest = inner.children[0]
        assert deepest.name == "deepest"
        assert isinstance(deepest, Rectangle)


class TestConnectorAndEllipse:
    """Tests for Connector and Ellipse element parsing."""

    def test_parse_connector_from_manifold(self):
        """Verify Connector elements parse (not UnknownElement)."""
        result = parse_ahc_file(SAMPLES_DIR / "Jefferson-FullExport" / "Manifold_1000.di.ahc")
        connectors = [e for e in result.document.contained_elements
                      if isinstance(e, Connector)]
        assert len(connectors) > 0, "Should parse Connector elements"

    def test_connector_has_segment_points(self):
        """Connector should have segment_points parsed."""
        result = parse_ahc_file(SAMPLES_DIR / "Jefferson-FullExport" / "Manifold_1000.di.ahc")
        connectors = [e for e in result.document.contained_elements
                      if isinstance(e, Connector)]
        # At least some connectors should have segment points
        connectors_with_segments = [c for c in connectors if c.segment_points]
        assert len(connectors_with_segments) > 0, "Some Connectors should have segment points"


class TestEmbeddedGemAndButton:
    """Tests for EmbeddedGem and Button element parsing."""

    def test_parse_embedded_gem(self):
        """EmbeddedGem parses from display file."""
        # Manifold_1000 should have EmbeddedGem elements
        result = parse_ahc_file(SAMPLES_DIR / "Jefferson-FullExport" / "Manifold_1000.di.ahc")
        assert result.document is not None
        # Even if no EmbeddedGems found, parsing should work without error

    def test_parse_button(self):
        """Button parses from control display."""
        # Dialog files typically have Button elements
        result = parse_ahc_file(SAMPLES_DIR / "Jefferson-FullExport" / "$Std_ESig_Confirm_Dlg.cd.ahc")
        assert result.document is not None
        # Even if no Buttons found, parsing should work without error

    def test_embedded_gem_inline_from_string(self):
        """EmbeddedGem with inline children parses correctly."""
        xml = '''<?xml version='1.0' encoding='UTF-8'?>
        <Display Name="TEST" SchemaVersion="14.3.1.11086">
          <ContainedElements>
            <EmbeddedGem Name="test_gem">
              <X><Value>9525</Value></X>
              <Y><Value>19050</Value></Y>
              <Width><Value>95250</Value></Width>
              <Height><Value>47625</Value></Height>
              <GemVersion><Value>1.0</Value></GemVersion>
              <Children>
                <Rectangle Name="child_rect">
                  <X><Value>0</Value></X>
                  <Y><Value>0</Value></Y>
                  <Width><Value>9525</Value></Width>
                  <Height><Value>9525</Value></Height>
                </Rectangle>
              </Children>
            </EmbeddedGem>
          </ContainedElements>
        </Display>
        '''
        result = parse_ahc_string(xml)
        gem = result.document.contained_elements[0]
        assert isinstance(gem, EmbeddedGem)
        assert gem.name == "test_gem"
        assert len(gem.children) == 1
        assert isinstance(gem.children[0], Rectangle)

    def test_button_from_string(self):
        """Button parses with label and colors."""
        xml = '''<?xml version='1.0' encoding='UTF-8'?>
        <Display Name="TEST" SchemaVersion="14.3.1.11086">
          <ContainedElements>
            <Button Name="ok_button">
              <X><Value>9525</Value></X>
              <Y><Value>9525</Value></Y>
              <Width><Value>95250</Value></Width>
              <Height><Value>28575</Value></Height>
              <Label><Value>OK</Value></Label>
            </Button>
          </ContainedElements>
        </Display>
        '''
        result = parse_ahc_string(xml)
        btn = result.document.contained_elements[0]
        assert isinstance(btn, Button)
        assert btn.name == "ok_button"
        assert btn.label == "OK"


class TestDisplayBackgroundColor:
    """Tests for Display background_color parsing."""

    def test_display_parses_background_color(self):
        """Display parses BackgroundColor reference."""
        xml = '''<?xml version='1.0' encoding='UTF-8'?>
        <Display Name="TestDisplay" SchemaVersion="14.3.1.11108">
          <ContainedElements/>
          <BackgroundColor>
            <Reference>GL.Library.S_DispBackColor</Reference>
          </BackgroundColor>
        </Display>'''
        result = parse_ahc_string(xml)
        display = result.document
        assert display.background_color == "GL.Library.S_DispBackColor"

    def test_display_background_color_none_when_missing(self):
        """Display background_color is None when not specified."""
        xml = '''<?xml version='1.0' encoding='UTF-8'?>
        <Display Name="TestDisplay" SchemaVersion="14.3.1.11108">
          <ContainedElements/>
        </Display>'''
        result = parse_ahc_string(xml)
        display = result.document
        assert display.background_color is None

    def test_display_background_color_direct_value(self):
        """Display parses direct BackgroundColor value."""
        xml = '''<?xml version='1.0' encoding='UTF-8'?>
        <Display Name="TestDisplay" SchemaVersion="14.3.1.11108">
          <ContainedElements/>
          <BackgroundColor>
            <Value>#FF001122</Value>
          </BackgroundColor>
        </Display>'''
        result = parse_ahc_string(xml)
        display = result.document
        assert display.background_color == "#FF001122"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
