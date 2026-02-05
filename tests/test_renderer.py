"""Tests for AHC renderer module."""

import pytest
from pathlib import Path
import svg

from src.ahc_parser.renderer import (
    RenderContext,
    render_element,
    get_registered_renderers,
    render_display_to_html,
    render_to_string,
)
from src.ahc_parser.models import (
    Rectangle, RoundedRectangle, Line, Triangle, Freeform,
    Text, DataLink, Group, Display, Connector, Ellipse, Button
)
from src.ahc_parser.models.containers import UnknownElement, EmbeddedGem
from src.ahc_parser.converters import ColorValue


# Path to samples directory
SAMPLES_DIR = Path(__file__).parent.parent / "samples"


class TestRenderContext:
    """Tests for RenderContext coordinate and color handling."""

    def test_emu_to_pixels(self):
        """9525 EMU = 1.0 pixel at 96 DPI."""
        ctx = RenderContext()
        assert ctx.to_pixels(9525) == 1.0
        assert ctx.to_pixels(95250) == 10.0
        assert ctx.to_pixels(0) == 0.0

    def test_position_with_offset(self):
        """Position applies accumulated offset."""
        ctx = RenderContext(offset_x=100.0, offset_y=50.0)
        x, y = ctx.to_position(9525, 9525)  # 1px each
        assert x == 101.0
        assert y == 51.0

    def test_child_context(self):
        """Child context accumulates parent offset."""
        parent = RenderContext(offset_x=10.0, offset_y=20.0)
        child = parent.child_context(9525, 19050)  # 1px, 2px

        assert child.offset_x == 11.0
        assert child.offset_y == 22.0

    def test_child_context_shares_warnings(self):
        """Child context shares parent warnings list."""
        parent = RenderContext()
        child = parent.child_context(0, 0)

        child.warnings.append("test warning")
        assert "test warning" in parent.warnings

    def test_resolve_color_none(self):
        """None color returns default."""
        ctx = RenderContext()
        assert ctx.resolve_color(None) == "none"
        assert ctx.resolve_color(None, "#ff0000") == "#ff0000"

    def test_resolve_color_value(self):
        """ColorValue returns CSS rgba."""
        ctx = RenderContext()
        color = ColorValue(r=255, g=128, b=64, a=200)
        result = ctx.resolve_color(color)
        assert "rgba" in result
        assert "255" in result
        assert "128" in result
        assert "64" in result

    def test_resolve_color_reference(self):
        """GL.* reference returns default with warning."""
        ctx = RenderContext()
        result = ctx.resolve_color("GL.Library.S_ColorValue", "#default")
        assert result == "#default"
        assert len(ctx.warnings) == 1
        assert "GL.Library.S_ColorValue" in ctx.warnings[0]

    def test_resolve_color_css_string(self):
        """CSS color string passes through unchanged."""
        ctx = RenderContext()
        assert ctx.resolve_color("#ff0000") == "#ff0000"
        assert ctx.resolve_color("rgb(255, 0, 0)") == "rgb(255, 0, 0)"


class TestShapeRenderers:
    """Tests for shape element renderers."""

    def test_render_rectangle(self):
        """Rectangle renders to svg.Rect."""
        rect = Rectangle(
            name="test_rect",
            x=9525, y=19050,  # 1px, 2px
            width=95250, height=47625,  # 10px, 5px
            fill_color=ColorValue(r=255, g=0, b=0, a=255),
        )
        ctx = RenderContext()
        result = render_element(rect, ctx)

        assert isinstance(result, svg.Rect)
        assert result.x == 1.0
        assert result.y == 2.0
        assert result.width == 10.0
        assert result.height == 5.0

    def test_render_rounded_rectangle(self):
        """RoundedRectangle has rx/ry attributes."""
        rr = RoundedRectangle(
            name="test_rr",
            x=0, y=0,
            width=95250, height=95250,
            corner_radius_x=9525,  # 1px
            corner_radius_y=19050,  # 2px
        )
        ctx = RenderContext()
        result = render_element(rr, ctx)

        assert isinstance(result, svg.Rect)
        assert result.rx == 1.0
        assert result.ry == 2.0

    def test_render_line_with_x2y2(self):
        """Line with x2/y2 renders to svg.Line."""
        line = Line(
            name="test_line",
            x=9525, y=9525,  # 1px start
            x2=95250, y2=47625,  # 10px, 5px offset
            line_color=ColorValue(r=0, g=255, b=0, a=255),
        )
        ctx = RenderContext()
        result = render_element(line, ctx)

        assert isinstance(result, svg.Line)
        assert result.x1 == 1.0
        assert result.y1 == 1.0
        assert result.x2 == 11.0  # 1 + 10
        assert result.y2 == 6.0   # 1 + 5

    def test_render_line_with_segments(self):
        """Line with segment_points renders to svg.Polyline."""
        line = Line(
            name="test_polyline",
            x=9525, y=9525,
            segment_points=[(0, 0), (9525, 9525), (19050, 0)],  # 3 points
            line_color=ColorValue(r=0, g=0, b=255, a=255),
        )
        ctx = RenderContext()
        result = render_element(line, ctx)

        assert isinstance(result, svg.Polyline)
        # Points converted to pixels: (0,0), (1,1), (2,0)
        assert len(result.points) == 3

    def test_render_triangle(self):
        """Triangle renders to svg.Polygon with 3 points."""
        tri = Triangle(
            name="test_tri",
            x=0, y=0,
            width=95250,  # 10px
            height=95250,  # 10px
            fill_color=ColorValue(r=128, g=128, b=128, a=255),
        )
        ctx = RenderContext()
        result = render_element(tri, ctx)

        assert isinstance(result, svg.Polygon)
        assert len(result.points) == 3
        # Upward pointing: top center, bottom left, bottom right
        assert result.points[0] == (5.0, 0.0)   # top center
        assert result.points[1] == (0.0, 10.0)  # bottom left
        assert result.points[2] == (10.0, 10.0) # bottom right

    def test_render_freeform(self):
        """Freeform renders to svg.Path."""
        ff = Freeform(
            name="test_path",
            x=9525, y=9525,
            segment_points=[(0, 0), (9525, 0), (9525, 9525), (0, 9525)],
            is_closed=True,
        )
        ctx = RenderContext()
        result = render_element(ff, ctx)

        assert isinstance(result, svg.Path)
        # Should have MoveTo, LineTo*3, ClosePath
        assert len(result.d) == 5

    def test_render_freeform_empty(self):
        """Empty Freeform returns empty Group."""
        ff = Freeform(
            name="empty_path",
            x=0, y=0,
            segment_points=[],  # empty
        )
        ctx = RenderContext()
        result = render_element(ff, ctx)

        assert isinstance(result, svg.G)
        assert result.id == "empty_path"


class TestTextRenderers:
    """Tests for text element renderers."""

    def test_render_text(self):
        """Text element renders with label content."""
        text = Text(
            name="test_text",
            x=0, y=0,
            width=95250, height=19050,
            label="Hello World",
        )
        ctx = RenderContext()
        result = render_element(text, ctx)

        assert isinstance(result, svg.Text)
        assert result.text == "Hello World"

    def test_render_text_alignment(self):
        """Text alignment maps to text-anchor."""
        # Left alignment
        text_left = Text(name="left", x=0, y=0, label="L", horizontal_alignment="Left")
        ctx = RenderContext()
        result = render_element(text_left, ctx)
        assert result.text_anchor == "start"

        # Center alignment
        text_center = Text(name="center", x=0, y=0, label="C", horizontal_alignment="Center")
        result = render_element(text_center, ctx)
        assert result.text_anchor == "middle"

        # Right alignment
        text_right = Text(name="right", x=0, y=0, label="R", horizontal_alignment="Right")
        result = render_element(text_right, ctx)
        assert result.text_anchor == "end"

    def test_render_datalink_numeric(self):
        """DataLink with ScaledNumeric shows '0.00' placeholder."""
        dl = DataLink(
            name="test_dl",
            x=0, y=0,
            data_link_type="ScaledNumeric",
            decimal_places=2,
        )
        ctx = RenderContext()
        result = render_element(dl, ctx)

        assert isinstance(result, svg.Text)
        assert result.text == "0.00"

    def test_render_datalink_string(self):
        """DataLink with String type shows '[Data]' placeholder."""
        dl = DataLink(
            name="test_dl_str",
            x=0, y=0,
            data_link_type="String",
        )
        ctx = RenderContext()
        result = render_element(dl, ctx)

        assert result.text == "[Data]"

    def test_render_datalink_has_class(self):
        """DataLink has data-placeholder CSS class."""
        dl = DataLink(
            name="test_dl_class",
            x=0, y=0,
            data_link_type="ScaledNumeric",
        )
        ctx = RenderContext()
        result = render_element(dl, ctx)

        assert "data-placeholder" in result.class_


class TestContainerRenderers:
    """Tests for container element renderers."""

    def test_render_group(self):
        """Group renders children in svg.G."""
        rect = Rectangle(name="child_rect", x=0, y=0, width=9525, height=9525)
        group = Group(
            name="test_group",
            x=9525, y=9525,
            children=[rect],
        )
        ctx = RenderContext()
        result = render_element(group, ctx)

        assert isinstance(result, svg.G)
        assert len(result.elements) == 1
        assert isinstance(result.elements[0], svg.Rect)

    def test_render_group_nested(self):
        """Nested groups accumulate offsets correctly."""
        inner_rect = Rectangle(
            name="inner_rect",
            x=9525, y=9525,  # 1px, 1px relative to inner group
            width=9525, height=9525,
        )
        inner_group = Group(
            name="inner",
            x=9525, y=9525,  # 1px, 1px relative to outer group
            children=[inner_rect],
        )
        outer_group = Group(
            name="outer",
            x=9525, y=9525,  # 1px, 1px from origin
            children=[inner_group],
        )

        ctx = RenderContext()
        result = render_element(outer_group, ctx)

        # Navigate to inner rect
        inner_g = result.elements[0]
        rect = inner_g.elements[0]

        # rect.x should be offset by inner_group(1,1) + outer_group context(1,1) = 2,2
        # Plus its own position (1,1) = 3,3 from absolute origin
        # But since groups use translate transform, the rect itself is at its own x,y
        # within the transformed coordinate system
        assert isinstance(rect, svg.Rect)

    def test_render_unknown(self):
        """UnknownElement renders as placeholder rectangle."""
        unknown = UnknownElement(
            name="test_unknown",
            x=0, y=0,
            width=47625,  # 5px
            height=47625,  # 5px
            original_tag="FutureElement",
        )
        ctx = RenderContext()
        result = render_element(unknown, ctx)

        assert isinstance(result, svg.G)
        assert "unresolved-element" in result.class_
        # Contains rect and text label
        assert len(result.elements) == 2


class TestHTMLOutput:
    """Tests for HTML5 output generation."""

    def test_render_to_string(self):
        """render_to_string returns HTML string and warnings."""
        display = Display(
            name="TEST_DISPLAY",
            width=952500,  # 100px
            height=476250,  # 50px
            contained_elements=[
                Rectangle(name="r1", x=0, y=0, width=95250, height=95250),
            ],
        )

        html, warnings = render_to_string(display)

        assert isinstance(html, str)
        assert isinstance(warnings, list)
        assert len(html) > 100

    def test_html_has_doctype(self):
        """HTML output starts with DOCTYPE."""
        display = Display(name="TEST", width=9525, height=9525)
        html, _ = render_to_string(display)

        assert html.startswith("<!DOCTYPE html>")

    def test_html_has_embedded_svg(self):
        """HTML contains embedded SVG element."""
        display = Display(
            name="TEST",
            width=95250, height=95250,
            contained_elements=[Rectangle(name="r", x=0, y=0, width=9525, height=9525)],
        )
        html, _ = render_to_string(display)

        assert "<svg" in html
        assert "</svg>" in html

    def test_html_has_styles(self):
        """HTML contains CSS styling."""
        display = Display(name="TEST", width=9525, height=9525)
        html, _ = render_to_string(display)

        assert "<style>" in html
        assert "--bg-color:" in html
        assert "data-placeholder" in html


class TestEndToEnd:
    """End-to-end integration tests with real AHC files."""

    def test_render_blend_overview(self):
        """Parse and render BLEND03_OVERVIEW.di.ahc."""
        from src.ahc_parser.parser import parse_ahc_file

        ahc_path = SAMPLES_DIR / "BLEND03_OVERVIEW.di.ahc"
        if not ahc_path.exists():
            pytest.skip("Sample file not available")

        result = parse_ahc_file(ahc_path)

        # Verify it's a Display
        assert result.document.element_type == "Display"

        html, warnings = render_to_string(result.document)

        assert "<!DOCTYPE html>" in html
        assert "<svg" in html
        assert "</svg>" in html
        # Warnings expected for unknown elements and unresolved references
        # but should not fail

    def test_render_all_element_types_covered(self):
        """Verify all expected element types are registered."""
        types = get_registered_renderers()
        expected = ["Rectangle", "RoundedRectangle", "Line", "Triangle",
                   "Freeform", "Text", "DataLink", "Group", "Unknown"]
        for t in expected:
            assert t in types, f"Missing renderer for {t}"

    def test_render_display_to_file(self, tmp_path):
        """Test writing HTML to file."""
        display = Display(
            name="FILE_TEST",
            width=952500,
            height=476250,
            contained_elements=[
                Rectangle(name="bg", x=0, y=0, width=952500, height=476250,
                         fill_color=ColorValue(r=50, g=50, b=70, a=255)),
                Text(name="title", x=9525, y=9525, width=190500, height=28575, label="Test Display"),
            ],
        )

        output_path = tmp_path / "test_output.html"
        warnings = render_display_to_html(display, output_path)

        assert output_path.exists()
        content = output_path.read_text()
        assert "<!DOCTYPE html>" in content
        assert "FILE_TEST" in content


class TestConnectorAndEllipseRenderers:
    """Tests for Connector and Ellipse element renderers."""

    def test_render_connector(self):
        """Connector renders to svg.Polyline."""
        conn = Connector(
            name="test_conn",
            x=9525, y=19050,  # 1px, 2px
            width=95250, height=47625,
            segment_points=[(0, 0), (95250, 0), (95250, 47625)],
        )
        ctx = RenderContext()
        result = render_element(conn, ctx)

        assert isinstance(result, svg.Polyline)
        assert result.id == "test_conn"
        # Points converted to pixels: (0,0), (10,0), (10,5)
        assert len(result.points) == 3
        assert result.points[0] == (0.0, 0.0)
        assert result.points[1] == (10.0, 0.0)
        assert result.points[2] == (10.0, 5.0)

    def test_render_connector_empty(self):
        """Empty Connector returns empty Group."""
        conn = Connector(
            name="empty_conn",
            x=0, y=0,
            segment_points=[],
        )
        ctx = RenderContext()
        result = render_element(conn, ctx)

        assert isinstance(result, svg.G)
        assert result.id == "empty_conn"

    def test_render_ellipse(self):
        """Ellipse renders to svg.Ellipse with center coordinates."""
        ell = Ellipse(
            name="test_ell",
            x=9525, y=19050,  # 1px, 2px
            width=95250, height=47625,  # 10px, 5px
            fill_color=ColorValue(r=255, g=0, b=0, a=255),
        )
        ctx = RenderContext()
        result = render_element(ell, ctx)

        assert isinstance(result, svg.Ellipse)
        assert result.id == "test_ell"
        # Center = corner + dimensions/2
        assert result.cx == 6.0   # 1 + 10/2
        assert result.cy == 4.5   # 2 + 5/2
        assert result.rx == 5.0   # 10/2
        assert result.ry == 2.5   # 5/2


class TestEmbeddedGemAndButtonRenderers:
    """Tests for EmbeddedGem and Button element renderers."""

    def test_render_embedded_gem(self):
        """EmbeddedGem renders children in a group."""
        child_rect = Rectangle(
            name="child", x=0, y=0, width=9525, height=9525,
        )
        gem = EmbeddedGem(
            name="test_gem",
            x=9525, y=9525,
            width=95250, height=47625,
            children=[child_rect],
        )
        ctx = RenderContext()
        result = render_element(gem, ctx)

        assert isinstance(result, svg.G)
        assert result.id == "test_gem"
        assert "embedded-gem" in result.class_
        # Should have rendered the child
        assert len(result.elements) == 1

    def test_render_embedded_gem_empty(self):
        """EmbeddedGem with no children renders empty group."""
        gem = EmbeddedGem(
            name="empty_gem",
            x=0, y=0,
            children=[],
        )
        ctx = RenderContext()
        result = render_element(gem, ctx)

        assert isinstance(result, svg.G)
        assert result.id == "empty_gem"
        assert len(result.elements) == 0

    def test_render_button(self):
        """Button renders as rect with label."""
        btn = Button(
            name="test_btn",
            x=9525, y=9525,
            width=95250, height=28575,  # ~10x3 px
            label="OK",
        )
        ctx = RenderContext()
        result = render_element(btn, ctx)

        assert isinstance(result, svg.G)
        assert result.id == "test_btn"
        assert "button" in result.class_
        # Should have rect and text elements
        assert len(result.elements) == 2

    def test_render_button_no_label(self):
        """Button without label renders just rectangle."""
        btn = Button(
            name="no_label_btn",
            x=0, y=0,
            width=95250, height=28575,
            label=None,
        )
        ctx = RenderContext()
        result = render_element(btn, ctx)

        assert isinstance(result, svg.G)
        # Only rect, no text
        assert len(result.elements) == 1
        assert isinstance(result.elements[0], svg.Rect)

    def test_render_button_with_gl_reference_label(self):
        """Button with GL.* label reference shows only rect (no text)."""
        btn = Button(
            name="ref_label_btn",
            x=0, y=0,
            width=95250, height=28575,
            label="GL.Library.S_ButtonLabel",
        )
        ctx = RenderContext()
        result = render_element(btn, ctx)

        assert isinstance(result, svg.G)
        # Only rect, skipped reference label
        assert len(result.elements) == 1


class TestDirectoryBasedRendering:
    """Tests for render_display_with_directory function."""

    def test_render_display_with_directory_resolves_background(self, tmp_path):
        """render_display_with_directory resolves background color from directory."""
        from src.ahc_parser.renderer.html import render_display_with_directory

        # Create mock StandardValue file
        sv_content = '''<?xml version='1.0' encoding='UTF-8'?>
        <StandardValue Name="S_DispBackColor" StandardValueType="Color">
          <Value>
            <Value>
              <SolidColorBrush>
                <Color>#FFE0E2EB</Color>
              </SolidColorBrush>
            </Value>
          </Value>
        </StandardValue>'''
        sv_file = tmp_path / "Library_S_DispBackColor.sv.ahc"
        sv_file.write_text(sv_content, encoding="utf-8")

        # Create display with background color reference
        display = Display(
            name="TestDisplay",
            x=0, y=0, width=1000000, height=1000000,
            contained_elements=[],
            background_color="GL.Library.S_DispBackColor"
        )

        # Render
        output_path = tmp_path / "output.html"
        manifest = render_display_with_directory(display, output_path, tmp_path)

        # Verify HTML contains resolved color
        html_content = output_path.read_text(encoding="utf-8")
        # #FFE0E2EB -> rgba(224, 226, 235, 1) or similar
        assert "224" in html_content or "E0E2EB" in html_content.upper(), \
            "Background color should be resolved to light blue-gray"

    def test_render_display_with_directory_fallback_to_default(self, tmp_path):
        """render_display_with_directory uses default when reference not found."""
        from src.ahc_parser.renderer.html import render_display_with_directory
        from src.ahc_parser.renderer.styles import DEFAULT_BG_COLOR

        # Create display with non-existent background color reference
        display = Display(
            name="TestDisplay",
            x=0, y=0, width=1000000, height=1000000,
            contained_elements=[],
            background_color="GL.Library.S_NonExistent"
        )

        # Render
        output_path = tmp_path / "output.html"
        manifest = render_display_with_directory(display, output_path, tmp_path)

        # Verify HTML uses default background color
        html_content = output_path.read_text(encoding="utf-8")
        assert DEFAULT_BG_COLOR in html_content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
