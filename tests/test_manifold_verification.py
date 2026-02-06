"""Verification tests for Manifold_1000 rendering (VERF requirements).

This module provides automated verification of VERF-02, VERF-03, and VERF-04
requirements for the AHC-to-HTML5 converter v1.1.

VERF-01 (visual layout match) requires human verification via the checkpoint.

Requirements verified:
- VERF-02: No "Unknown Element" placeholders for Connector/EmbeddedGem/Ellipse/Button
- VERF-03: Pipe colors match steel blue #6B8DAF
- VERF-04: Background color matches light blue-gray #E0E2EB
"""

import pytest
from pathlib import Path

from src.ahc_parser.parser import parse_ahc_file
from src.ahc_parser.renderer.html import render_display_with_directory


# Paths for verification tests
JEFFERSON_DIR = Path("samples/Jefferson-FullExport")
OUTPUT_DIR = Path("output/verification")


@pytest.fixture(scope="module")
def manifold_html():
    """
    Parse and render Manifold_1000.di.ahc for verification tests.

    This fixture is module-scoped to avoid re-rendering for each test.
    Returns (html_content, manifest) tuple.
    """
    # Ensure output directory exists
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Parse the display
    ahc_path = JEFFERSON_DIR / "Manifold_1000.di.ahc"
    result = parse_ahc_file(ahc_path)

    # Render with directory-based resolution
    output_path = OUTPUT_DIR / "Manifold_1000.html"
    manifest = render_display_with_directory(
        result.document,
        output_path,
        JEFFERSON_DIR
    )

    # Read rendered HTML
    html_content = output_path.read_text(encoding="utf-8")

    return html_content, manifest


class TestManifoldVerification:
    """Automated verification tests for Manifold_1000 rendering."""

    def test_no_unknown_elements(self, manifold_html):
        """
        VERF-02: No 'Unknown Element' placeholders for Connector/EmbeddedGem/Ellipse/Button.

        Verifies that the v1.1 element types render properly without falling back
        to red placeholder styling. Note: Some gems with circular self-references
        (e.g., Library.Window_Title -> Library.Window_Title) may still show as
        unresolved, but this is a known limitation unrelated to VERF-02.
        """
        html, manifest = manifold_html

        # Check for "Unknown Element: Connector" etc (the v1.1 element types)
        # These specific element types should NOT appear as unknown
        assert "Unknown Element: Connector" not in html, \
            "Found 'Unknown Element: Connector' - Connector renderer not registered"
        assert "Unknown Element: EmbeddedGem" not in html, \
            "Found 'Unknown Element: EmbeddedGem' - EmbeddedGem renderer not registered"
        assert "Unknown Element: Ellipse" not in html, \
            "Found 'Unknown Element: Ellipse' - Ellipse renderer not registered"
        assert "Unknown Element: Button" not in html, \
            "Found 'Unknown Element: Button' - Button renderer not registered"

        # Verify Connector elements rendered (not as placeholders)
        # Connectors produce polyline elements - check they exist
        polyline_count = html.count("<polyline")
        assert polyline_count > 200, \
            f"Expected 200+ polylines from Connectors, found {polyline_count}"

        # Verify embedded-gem class exists (from EmbeddedGem renderer)
        assert "embedded-gem" in html, \
            "No embedded-gem class found - EmbeddedGem not rendering properly"

        # Verify ellipse elements rendered
        ellipse_count = html.count("<ellipse")
        assert ellipse_count > 0, \
            "No ellipse elements found - Ellipse not rendering properly"

        # Verify button class exists (from Button renderer)
        assert "button" in html, \
            "No button class found - Button not rendering properly"

    def test_background_color_correct(self, manifold_html):
        """
        VERF-04: Background color is light blue-gray #E0E2EB.

        Verifies the display background color was resolved from
        GL.Library.S_DispBackColor to the correct ARGB value.
        """
        html, manifest = manifold_html

        # #E0E2EB = RGB(224, 226, 235)
        # Check for rgba format in CSS
        assert "rgba(224, 226, 235" in html, \
            "Expected background color rgba(224, 226, 235, ...) not found in HTML"

    def test_pipe_color_correct(self, manifold_html):
        """
        VERF-03: Pipe colors are steel blue #6B8DAF.

        Verifies the connector/pipe elements use the correct steel blue color
        resolved from GL.Library.S_Color_Pipe.
        """
        html, manifest = manifold_html

        # #6B8DAF = RGB(107, 141, 175)
        # Check for rgba format in SVG stroke/fill attributes
        pipe_color_count = html.count("rgba(107, 141, 175")

        # Manifold_1000 has 245 connector elements, expect multiple color references
        assert pipe_color_count >= 100, \
            f"Expected at least 100 pipe color references, found {pipe_color_count}"

    def test_element_coverage(self, manifold_html):
        """
        Verify expected element counts are rendered.

        Checks that the renderer produces a reasonable number of SVG elements
        indicating comprehensive coverage of the display content.
        """
        html, manifest = manifold_html

        # Connectors and Lines produce polyline elements
        polyline_count = html.count("<polyline")
        assert polyline_count >= 400, \
            f"Expected at least 400 polylines (connectors/lines), found {polyline_count}"

        # Ellipse elements
        ellipse_count = html.count("<ellipse")
        assert ellipse_count >= 40, \
            f"Expected at least 40 ellipses, found {ellipse_count}"

        # Rectangle elements (from various sources)
        rect_count = html.count("<rect")
        assert rect_count >= 100, \
            f"Expected at least 100 rectangles, found {rect_count}"

        # Text elements
        text_count = html.count("<text")
        assert text_count >= 50, \
            f"Expected at least 50 text elements, found {text_count}"

    def test_no_gem_placeholders(self, manifold_html):
        """
        Verify zero gem placeholder text in rendered output.

        All 236 gems in Manifold_1000 should resolve to actual SVG graphics,
        not "[Gem: ... - not found]" placeholder text. This catches the
        double-push bug where false circular-reference detection caused
        every gem to fail resolution.
        """
        html, manifest = manifold_html

        # Catch ALL "[Gem: X - not found]" placeholders
        assert "- not found]" not in html, \
            "Found '[Gem: ... - not found]' placeholder text - gems not resolving"

        # No gem placeholder brackets should appear at all
        gem_placeholder_count = html.count("[Gem:")
        assert gem_placeholder_count == 0, \
            f"Found {gem_placeholder_count} '[Gem:' placeholder(s) in output"

        # Verify gem-instance class appears (positive check that gems rendered)
        gem_instance_count = html.count("gem-instance")
        assert gem_instance_count > 200, \
            f"Expected 200+ gem-instance elements, found {gem_instance_count}"

    def test_no_dark_background(self, manifold_html):
        """
        Verify the display background is light blue-gray, not dark theme.

        The dark theme default (#1a1a2e) must NOT appear. The CSS variable
        --bg-color must be set to rgba(224, 226, 235, ...) which is the
        resolved value of GL.Library.S_DispBackColor.
        """
        html, manifest = manifold_html

        # Dark theme default must NOT appear
        assert "#1a1a2e" not in html, \
            "Found dark theme default #1a1a2e - background color not resolved"

        # Verify the CSS variable is set to the correct light blue-gray
        assert "rgba(224, 226, 235" in html, \
            "Expected --bg-color: rgba(224, 226, 235, ...) not found in HTML"

    def test_no_unresolved_dependencies(self, manifold_html):
        """
        Verify style and gem resolution succeeded with no critical unresolved items.

        Checks the dependency manifest to ensure GL.* style references
        for colors were successfully resolved from the directory, and
        that no gems remain unresolved.
        """
        html, manifest = manifold_html

        # Check for unresolved styles (using manifest dict structure)
        unresolved_styles = manifest.unresolved["styles"]
        assert len(unresolved_styles) == 0, \
            f"Found unresolved styles: {[s.get('ref') for s in unresolved_styles]}"

        # Check for unresolved gems
        unresolved_gems = manifest.unresolved["gems"]
        assert len(unresolved_gems) == 0, \
            f"Found unresolved gems: {unresolved_gems}"

        # Check resolved styles include key references
        resolved_styles = manifest.resolved["styles"]
        assert len(resolved_styles) > 0, \
            "No styles were resolved - directory resolver may not be working"

        # Verify background color style was resolved (key v1.1 requirement)
        # GL.Library.S_DispBackColor should be in resolved styles
        bg_resolved = any("DispBackColor" in s for s in resolved_styles)
        assert bg_resolved, \
            f"Background color style not resolved. Resolved: {resolved_styles}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
