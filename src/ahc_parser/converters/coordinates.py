"""EMU to pixel coordinate conversion."""

# EMU constants (English Metric Units)
EMU_PER_INCH = 914400
DEFAULT_DPI = 96
EMU_PER_PIXEL = EMU_PER_INCH // DEFAULT_DPI  # 9525


def emu_to_pixels(emu: int) -> int:
    """
    Convert EMU to pixels at 96 DPI.

    Args:
        emu: Value in English Metric Units

    Returns:
        Value in pixels, rounded to nearest integer
    """
    return round(emu / EMU_PER_PIXEL)


def emu_to_pixels_float(emu: int) -> float:
    """
    Convert EMU to pixels as float (for SVG precision).

    Args:
        emu: Value in English Metric Units

    Returns:
        Value in pixels as float
    """
    return emu / EMU_PER_PIXEL
