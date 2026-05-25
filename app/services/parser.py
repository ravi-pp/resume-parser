"""
Resume parser service.
Handles file type detection and raw text extraction from PDF and DOCX files.
"""
import io
from pathlib import Path

import fitz  # PyMuPDF
from docx import Document
from loguru import logger


SUPPORTED_EXTENSIONS = {".pdf", ".docx"}


class ParserService:
    """Extracts plain text from uploaded resume files."""

    def extract_text(self, file_bytes: bytes, filename: str) -> str:
        """
        Extract raw text from a PDF or DOCX file.

        Args:
            file_bytes: Raw bytes of the uploaded file.
            filename: Original filename (used to determine file type).

        Returns:
            Extracted text as a single string.

        Raises:
            ValueError: If the file type is unsupported or extraction fails.
        """
        suffix = Path(filename).suffix.lower()

        if suffix not in SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file type '{suffix}'. Supported: {', '.join(SUPPORTED_EXTENSIONS)}"
            )

        logger.info(f"Extracting text from '{filename}' ({len(file_bytes)} bytes)")

        if suffix == ".pdf":
            return self._extract_from_pdf(file_bytes, filename)
        elif suffix == ".docx":
            return self._extract_from_docx(file_bytes, filename)

        raise ValueError(f"Unhandled file type: {suffix}")

    def _extract_from_pdf(self, file_bytes: bytes, filename: str) -> str:
        """
        Extract text from a PDF using PyMuPDF.

        Args:
            file_bytes: Raw PDF bytes.
            filename: Filename for logging.

        Returns:
            Concatenated text from all pages.
        """
        try:
            doc = fitz.open(stream=file_bytes, filetype="pdf")
            pages_text = []

            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text("text")
                if text.strip():
                    pages_text.append(text)

            doc.close()
            full_text = "\n".join(pages_text)
            logger.info(f"PDF '{filename}': extracted {len(full_text)} chars from {len(pages_text)} pages")

            if not full_text.strip():
                raise ValueError("PDF appears to be empty or image-only (no extractable text).")

            return full_text

        except fitz.FileDataError as e:
            logger.error(f"PyMuPDF failed to open '{filename}': {e}")
            raise ValueError(f"Could not read PDF file: {e}") from e

    def _extract_from_docx(self, file_bytes: bytes, filename: str) -> str:
        """
        Extract text from a DOCX file using python-docx.

        Args:
            file_bytes: Raw DOCX bytes.
            filename: Filename for logging.

        Returns:
            Concatenated paragraph text.
        """
        try:
            doc = Document(io.BytesIO(file_bytes))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

            # Also extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            paragraphs.append(cell.text.strip())

            full_text = "\n".join(paragraphs)
            logger.info(f"DOCX '{filename}': extracted {len(full_text)} chars")

            if not full_text.strip():
                raise ValueError("DOCX appears to be empty.")

            return full_text

        except Exception as e:
            logger.error(f"python-docx failed on '{filename}': {e}")
            raise ValueError(f"Could not read DOCX file: {e}") from e
