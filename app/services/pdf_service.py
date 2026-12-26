"""PDF text extraction service with pypdf primary and pure-Python fallback."""

from __future__ import annotations

import re
import zlib
from pathlib import Path


def _extract_with_pypdf(pdf_bytes: bytes) -> str:
    import io
    from pypdf import PdfReader  # type: ignore

    reader = PdfReader(io.BytesIO(pdf_bytes))
    chunks: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            chunks.append(text.strip())
    return "\n\n".join(chunks)


def _decode_pdf_literal(raw: bytes) -> str:
    """Decode common escape sequences in a PDF literal string."""
    out = bytearray()
    i = 0
    n = len(raw)
    escapes = {b"n"[0]: 10, b"r"[0]: 13, b"t"[0]: 9, b"b"[0]: 8, b"f"[0]: 12}
    while i < n:
        ch = raw[i]
        if ch == 92 and i + 1 < n:  # backslash
            nxt = raw[i + 1]
            if nxt in escapes:
                out.append(escapes[nxt])
                i += 2
                continue
            if 48 <= nxt <= 55:  # octal escape
                oct_digits = raw[i + 1 : i + 4]
                match = re.match(rb"[0-7]{1,3}", oct_digits)
                if match:
                    out.append(int(match.group(0), 8) & 0xFF)
                    i += 1 + len(match.group(0))
                    continue
            out.append(nxt)
            i += 2
        else:
            out.append(ch)
            i += 1
    return out.decode("latin-1", errors="ignore")


def _extract_strings_from_content(data: bytes) -> list[str]:
    """Extract literal text runs from PDF Tj / TJ operators."""
    fragments: list[str] = []
    for match in re.finditer(rb"\((?:\\.|[^\\()])*\)", data):
        text = _decode_pdf_literal(match.group(0)[1:-1])
        if text:
            fragments.append(text)
    return fragments


def _extract_pure_python(pdf_bytes: bytes) -> str:
    """Lightweight pure-Python PDF text extractor for uncompressed & FlateDecode streams."""
    collected: list[str] = []

    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, re.DOTALL):
        stream_data = match.group(1)
        decoded = stream_data
        try:
            decoded = zlib.decompress(stream_data)
        except zlib.error:
            pass
        if b"BT" in decoded or b"Tj" in decoded or b"TJ" in decoded:
            parts = _extract_strings_from_content(decoded)
            if parts:
                collected.append(" ".join(parts))

    if not collected:
        fallback = _extract_strings_from_content(pdf_bytes)
        if fallback:
            collected.append(" ".join(fallback))

    text = "\n".join(collected)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> tuple[str, str]:
    """Extract readable text from PDF bytes.

    Returns (extracted_text, method_name).
    """
    if not pdf_bytes or not pdf_bytes.startswith(b"%PDF-"):
        raise ValueError("File is not a valid PDF document.")

    try:
        text = _extract_with_pypdf(pdf_bytes)
        if text.strip():
            return (text.strip(), "pypdf")
    except ImportError:
        pass
    except Exception:
        pass

    text = _extract_pure_python(pdf_bytes)
    return (text, "builtin-stream-parser")


def extract_text_from_pdf_file(path: Path) -> tuple[str, str]:
    return extract_text_from_pdf_bytes(path.read_bytes())
