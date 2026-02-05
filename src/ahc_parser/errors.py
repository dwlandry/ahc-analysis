"""Warning and error types for AHC parsing."""

from dataclasses import dataclass, field
from typing import List, Optional, TYPE_CHECKING
from enum import Enum

if TYPE_CHECKING:
    from .models.base import BaseElement


class WarningSeverity(Enum):
    """Severity level for parsing warnings."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@dataclass
class ParseWarning:
    """Warning collected during parsing."""
    file_path: str
    line_number: Optional[int]
    message: str
    severity: WarningSeverity = WarningSeverity.WARNING
    element_name: Optional[str] = None


@dataclass
class ParseResult:
    """Result of parsing an AHC file."""
    document: 'BaseElement'  # Will be Document subclass
    warnings: List[ParseWarning] = field(default_factory=list)
    schema_version: Optional[str] = None

    @property
    def has_errors(self) -> bool:
        """Check if any warnings are errors."""
        return any(w.severity == WarningSeverity.ERROR for w in self.warnings)


class ParseError(Exception):
    """Fatal parsing error (malformed XML)."""
    pass
