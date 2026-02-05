"""
Database session for AHC component resolution.

Provides SQLite access for querying compressed AHC content (GemClass, SharedValue files)
with zstd streaming decompression.
"""

import io
import logging
import sqlite3
from typing import Optional

import zstandard as zstd

logger = logging.getLogger(__name__)


class DatabaseSession:
    """
    Database session for component resolution.

    Implements context manager pattern for automatic connection cleanup.
    Use with 'with' statement to ensure connections are properly closed.

    Example:
        with DatabaseSession("ahc_samples.db") as db:
            data = db.query_file("%REACTOR_VESSEL4.gc.ahc")
            if data:
                xml_content = db.decompress(data)
    """

    def __init__(self, db_path: str):
        """
        Initialize database session.

        Args:
            db_path: Path to SQLite database containing compressed_files table
        """
        self.db_path = db_path
        self._conn: Optional[sqlite3.Connection] = None

    def __enter__(self) -> "DatabaseSession":
        """Open database connection."""
        self._conn = sqlite3.connect(self.db_path)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        """Close database connection if open."""
        if self._conn:
            self._conn.close()
            self._conn = None
        return False  # Don't suppress exceptions

    def query_file(self, pattern: str) -> Optional[bytes]:
        """
        Query compressed content by filename pattern.

        Uses LIKE pattern matching on sha256_original column.

        Args:
            pattern: SQL LIKE pattern (e.g., "%REACTOR_VESSEL4.gc.ahc")

        Returns:
            Compressed bytes from data column, or None if not found
        """
        if not self._conn:
            logger.warning("DatabaseSession: query_file called without active connection")
            return None

        try:
            cursor = self._conn.execute(
                "SELECT data FROM compressed_files WHERE sha256_original LIKE ?",
                (pattern,)
            )
            row = cursor.fetchone()
            return row[0] if row else None
        except sqlite3.Error as e:
            logger.warning(f"DatabaseSession: query error for pattern '{pattern}': {e}")
            return None

    def decompress(self, data: bytes) -> Optional[str]:
        """
        Decompress zstd-compressed content.

        Uses stream_reader for content without size in frame header (zstd-3).

        Args:
            data: Compressed bytes from database

        Returns:
            Decompressed UTF-8 string, or None on error
        """
        try:
            decompressor = zstd.ZstdDecompressor()
            with decompressor.stream_reader(io.BytesIO(data)) as reader:
                return reader.read().decode('utf-8')
        except zstd.ZstdError as e:
            logger.warning(f"DatabaseSession: decompression error: {e}")
            return None
        except UnicodeDecodeError as e:
            logger.warning(f"DatabaseSession: UTF-8 decode error: {e}")
            return None
