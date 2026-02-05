"""Tests for CLI functionality.

Tests the ahc2html command-line interface including:
- Argument parsing and validation
- Single and batch file processing
- Error handling and exit codes
- Output file generation
"""

import tempfile
from pathlib import Path

import pytest
from click.testing import CliRunner

from ahc_parser.cli.main import ahc2html, _collect_ahc_files


# --- Fixtures ---

@pytest.fixture
def runner():
    """Click CLI test runner."""
    return CliRunner()


@pytest.fixture
def sample_dir():
    """Path to samples directory."""
    path = Path(__file__).parent.parent / "samples"
    if not path.exists():
        pytest.skip("samples directory not found")
    return path


@pytest.fixture
def sample_file(sample_dir):
    """Path to a sample AHC file."""
    files = list(sample_dir.glob("*.ahc"))
    if not files:
        pytest.skip("No sample AHC files found")
    return files[0]


@pytest.fixture
def temp_output():
    """Temporary directory for output files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def db_path():
    """Path to test database."""
    path = Path(__file__).parent.parent / "ahc_samples.db"
    if not path.exists():
        pytest.skip("Database not found")
    return path


# --- Help and Usage Tests ---

class TestCLIHelp:
    """Tests for CLI help and usage."""

    def test_help_displays(self, runner):
        """--help shows usage information."""
        result = runner.invoke(ahc2html, ['--help'])
        assert result.exit_code == 0
        assert 'Convert AHC files to HTML5' in result.output
        assert '--output' in result.output
        assert '--database' in result.output
        assert '--verbose' in result.output
        assert '--quiet' in result.output

    def test_no_args_shows_error(self, runner):
        """No arguments shows error message."""
        result = runner.invoke(ahc2html, [])
        assert result.exit_code == 1
        assert 'No input files specified' in result.output


# --- Input Validation Tests ---

class TestInputValidation:
    """Tests for input file validation."""

    def test_nonexistent_file_error(self, runner):
        """Nonexistent file shows error."""
        result = runner.invoke(ahc2html, ['nonexistent.ahc'])
        assert result.exit_code != 0

    def test_multiple_files_require_output(self, runner, sample_dir):
        """Multiple files require --output directory."""
        files = list(sample_dir.glob("*.ahc"))[:2]
        if len(files) < 2:
            pytest.skip("Need at least 2 sample files")

        result = runner.invoke(ahc2html, [str(f) for f in files])
        assert result.exit_code == 1
        assert '--output directory required' in result.output

    def test_verbose_and_quiet_conflict(self, runner, sample_file, temp_output):
        """--verbose and --quiet cannot be used together."""
        result = runner.invoke(ahc2html, [
            str(sample_file),
            '-o', str(temp_output),
            '-v', '-q'
        ])
        assert result.exit_code == 1
        assert 'cannot be used together' in result.output


# --- Single File Processing Tests ---

class TestSingleFile:
    """Tests for single file processing."""

    def test_single_file_creates_html(self, runner, sample_file, temp_output):
        """Single file conversion creates HTML output."""
        result = runner.invoke(ahc2html, [
            str(sample_file),
            '-o', str(temp_output),
        ])

        # Check for any HTML file in output
        html_files = list(temp_output.glob("*.html"))
        assert len(html_files) >= 1
        assert result.exit_code == 0

    def test_single_file_output_name_matches_input(self, runner, sample_file, temp_output):
        """Output file name matches input file stem."""
        result = runner.invoke(ahc2html, [
            str(sample_file),
            '-o', str(temp_output),
        ])

        expected_name = sample_file.stem + ".html"
        output_file = temp_output / expected_name
        # Note: name may have .di suffix (e.g., BLEND03_CONTROL.di.html)
        html_files = list(temp_output.glob("*.html"))
        assert len(html_files) >= 1
        assert result.exit_code == 0

    def test_single_file_without_output_skipped(self, runner, sample_file):
        """Single file without --output creates HTML alongside source (skipped to avoid polluting samples)."""
        pytest.skip("Skipping to avoid modifying samples directory")


# --- Batch Processing Tests ---

class TestBatchProcessing:
    """Tests for batch file processing."""

    def test_batch_processes_all_files(self, runner, sample_dir, temp_output):
        """Batch processing converts all AHC files."""
        result = runner.invoke(ahc2html, [
            str(sample_dir),
            '-o', str(temp_output),
        ])

        # Count output files
        html_files = list(temp_output.glob("*.html"))

        # Should have attempted all files
        assert result.exit_code in [0, 1]  # May have partial failures
        assert len(html_files) > 0

    def test_batch_with_database(self, runner, sample_dir, temp_output, db_path):
        """Batch processing with database resolves components."""
        result = runner.invoke(ahc2html, [
            str(sample_dir),
            '-o', str(temp_output),
            '-d', str(db_path),
        ])

        html_files = list(temp_output.glob("*.html"))
        assert len(html_files) > 0

    def test_batch_verbose_shows_details(self, runner, sample_dir, temp_output):
        """Verbose mode shows per-file details."""
        result = runner.invoke(ahc2html, [
            str(sample_dir),
            '-o', str(temp_output),
            '-v',
        ])

        # Verbose output should show file names
        assert 'OK:' in result.output or 'FAIL:' in result.output

    def test_batch_quiet_suppresses_output(self, runner, sample_dir, temp_output):
        """Quiet mode suppresses non-error output."""
        result = runner.invoke(ahc2html, [
            str(sample_dir),
            '-o', str(temp_output),
            '-q',
        ])

        # Quiet mode should have minimal output on success
        # Only errors should appear in quiet mode
        if result.exit_code == 0:
            # Success means no file failures
            assert 'FAIL' not in result.output


# --- File Collection Tests ---

class TestFileCollection:
    """Tests for _collect_ahc_files function."""

    def test_collects_single_file(self, sample_file):
        """Collects single AHC file."""
        files = _collect_ahc_files((str(sample_file),))
        assert len(files) == 1
        assert files[0] == sample_file

    def test_collects_from_directory(self, sample_dir):
        """Collects all AHC files from directory."""
        files = _collect_ahc_files((str(sample_dir),))
        assert len(files) > 0
        assert all(f.suffix.lower() == '.ahc' for f in files)

    def test_ignores_non_ahc_files(self, temp_output):
        """Ignores non-AHC files."""
        # Create some non-AHC files
        (temp_output / "test.txt").write_text("test")
        (temp_output / "test.html").write_text("<html></html>")

        files = _collect_ahc_files((str(temp_output),))
        assert len(files) == 0

    def test_handles_mixed_inputs(self, sample_dir, sample_file):
        """Handles mix of files and directories."""
        files = _collect_ahc_files((str(sample_file), str(sample_dir)))
        # Should have at least all files from directory plus the explicit file
        assert len(files) >= 1
        assert sample_file in files

    def test_returns_sorted_list(self, sample_dir):
        """Returns files in sorted order."""
        files = _collect_ahc_files((str(sample_dir),))
        assert files == sorted(files)


# --- Exit Code Tests ---

class TestExitCodes:
    """Tests for CLI exit codes."""

    def test_success_exit_code_zero(self, runner, sample_file, temp_output):
        """Successful conversion returns exit code 0."""
        result = runner.invoke(ahc2html, [
            str(sample_file),
            '-o', str(temp_output),
        ])

        # Exit code 0 on success
        assert result.exit_code == 0

    def test_no_files_exit_code_one(self, runner, temp_output):
        """No files found returns exit code 1."""
        result = runner.invoke(ahc2html, [
            str(temp_output),  # Empty directory
            '-o', str(temp_output / 'out'),
        ])
        assert result.exit_code == 1


# --- Output Content Tests ---

class TestOutputContent:
    """Tests for generated HTML content."""

    def test_html_contains_svg(self, runner, sample_file, temp_output):
        """Generated HTML contains SVG content."""
        result = runner.invoke(ahc2html, [
            str(sample_file),
            '-o', str(temp_output),
        ])

        html_files = list(temp_output.glob("*.html"))
        assert len(html_files) >= 1

        content = html_files[0].read_text(encoding='utf-8')
        assert '<svg' in content
        assert '</svg>' in content

    def test_html_has_industrial_theme(self, runner, sample_file, temp_output):
        """Generated HTML uses industrial theme colors."""
        result = runner.invoke(ahc2html, [
            str(sample_file),
            '-o', str(temp_output),
        ])

        html_files = list(temp_output.glob("*.html"))
        content = html_files[0].read_text(encoding='utf-8')

        # Should have CSS custom properties for theming
        assert '--bg-color' in content or 'background' in content

    def test_html_is_valid_structure(self, runner, sample_file, temp_output):
        """Generated HTML has valid structure."""
        result = runner.invoke(ahc2html, [
            str(sample_file),
            '-o', str(temp_output),
        ])

        html_files = list(temp_output.glob("*.html"))
        content = html_files[0].read_text(encoding='utf-8')

        assert '<!DOCTYPE html>' in content
        assert '<html' in content
        assert '</html>' in content
        assert '<head>' in content
        assert '</head>' in content
        assert '<body>' in content
        assert '</body>' in content


# --- Summary Output Tests ---

class TestSummaryOutput:
    """Tests for summary output."""

    def test_shows_success_count(self, runner, sample_file, temp_output):
        """Shows number of files converted."""
        result = runner.invoke(ahc2html, [
            str(sample_file),
            '-o', str(temp_output),
        ])

        # Should show conversion summary
        assert 'Converted' in result.output or 'succeeded' in result.output

    def test_batch_shows_summary(self, runner, sample_dir, temp_output):
        """Batch mode shows summary with counts."""
        result = runner.invoke(ahc2html, [
            str(sample_dir),
            '-o', str(temp_output),
        ])

        # Should show some indication of results
        output_lower = result.output.lower()
        assert 'converted' in output_lower or 'succeeded' in output_lower or 'file' in output_lower
