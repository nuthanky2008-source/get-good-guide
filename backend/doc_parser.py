"""Zero-dependency document text extraction for TXT, DOCX, and PDF resumes."""

from __future__ import annotations

import io
import re
import zipfile
import zlib
import xml.etree.ElementTree as ET

ALLOWED_EXTENSIONS = {".txt", ".md", ".docx", ".pdf"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


def extract_resume_text(filename: str, raw_bytes: bytes) -> tuple[str, str | None]:
    """Return (extracted_text, warning_message_or_None)."""
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("File exceeds the 5 MB upload limit.")

    lower = (filename or "").lower()
    if lower.endswith(".docx"):
        return _extract_docx(raw_bytes)
    if lower.endswith(".pdf"):
        return _extract_pdf(raw_bytes)
    if lower.endswith(".txt") or lower.endswith(".md"):
        return _extract_plain(raw_bytes), None

    # Fallback sniff
    if raw_bytes.startswith(b"%PDF"):
        return _extract_pdf(raw_bytes)
    if raw_bytes.startswith(b"PK\x03\x04"):
        return _extract_docx(raw_bytes)
    raise ValueError("Unsupported file format. Please upload PDF, DOCX, TXT, or MD.")


def _extract_plain(raw_bytes: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            text = raw_bytes.decode(enc)
            return _normalize_whitespace(text)
        except UnicodeDecodeError:
            continue
    return _normalize_whitespace(raw_bytes.decode("utf-8", errors="ignore"))


def _extract_docx(raw_bytes: bytes) -> tuple[str, str | None]:
    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            if "word/document.xml" not in zf.namelist():
                raise ValueError("Invalid DOCX archive: missing document body.")
            xml_bytes = zf.read("word/document.xml")
    except zipfile.BadZipFile as exc:
        raise ValueError("Could not read DOCX file. Ensure it is not corrupted or password-protected.") from exc

    root = ET.fromstring(xml_bytes)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    lines: list[str] = []
    for para in root.findall(".//w:p", ns):
        parts: list[str] = []
        for elem in para.iter():
            tag = elem.tag.split("}")[-1]
            if tag == "t" and elem.text:
                parts.append(elem.text)
            elif tag == "tab":
                parts.append(" ")
            elif tag == "br":
                parts.append("\n")
        line = "".join(parts).strip()
        if line:
            lines.append(line)
    text = _normalize_whitespace("\n".join(lines))
    if not text:
        return "", "No selectable text found in DOCX. Try pasting your resume text directly."
    return text, None


def _decode_pdf_literal(token: bytes) -> str:
    out = bytearray()
    i = 0
    n = len(token)
    while i < n:
        ch = token[i]
        if ch == 0x5C and i + 1 < n:  # backslash escape
            nxt = token[i + 1]
            escapes = {
                ord("n"): 10,
                ord("r"): 13,
                ord("t"): 9,
                ord("b"): 8,
                ord("f"): 12,
                ord("("): ord("("),
                ord(")"): ord(")"),
                ord("\\"): ord("\\"),
            }
            if nxt in escapes:
                out.append(escapes[nxt])
                i += 2
                continue
            if ord("0") <= nxt <= ord("7"):
                oct_digits = token[i + 1 : i + 4]
                m = re.match(rb"[0-7]{1,3}", oct_digits)
                if m:
                    out.append(int(m.group(0), 8) & 0xFF)
                    i += 1 + len(m.group(0))
                    continue
            out.append(nxt)
            i += 2
        else:
            out.append(ch)
            i += 1
    try:
        return out.decode("utf-8")
    except UnicodeDecodeError:
        return out.decode("latin-1", errors="ignore")


def _extract_pdf_text_ops(stream_data: bytes) -> list[str]:
    chunks: list[str] = []
    # Match TJ arrays: [(foo) -12 (bar)] TJ
    for arr_match in re.finditer(rb"\[(.*?)\]\s*TJ", stream_data, flags=re.DOTALL):
        inner = arr_match.group(1)
        pieces: list[str] = []
        for tok in re.finditer(rb"\((?:\\.|[^\\()])*\)|-?\d+", inner):
            raw = tok.group(0)
            if raw.startswith(b"("):
                pieces.append(_decode_pdf_literal(raw[1:-1]))
            else:
                try:
                    if int(raw) < -180:
                        pieces.append(" ")
                except ValueError:
                    pass
        joined = "".join(pieces).strip()
        if joined:
            chunks.append(joined)
    # Match Tj operators: (Hello world) Tj
    for lit_match in re.finditer(rb"\(((?:\\.|[^\\()])*)\)\s*Tj", stream_data, flags=re.DOTALL):
        text = _decode_pdf_literal(lit_match.group(1)).strip()
        if text:
            chunks.append(text)
    return chunks


def _extract_pdf(raw_bytes: bytes) -> tuple[str, str | None]:
    chunks: list[str] = []
    # Try stream decompression first (handles FlateDecode PDFs created by Word, Docs, ReportLab, etc.)
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw_bytes, flags=re.DOTALL):
        payload = match.group(1)
        candidates = [payload]
        for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
            try:
                candidates.insert(0, zlib.decompress(payload, wbits))
                break
            except zlib.error:
                continue
        for cand in candidates:
            extracted = _extract_pdf_text_ops(cand)
            if extracted:
                chunks.extend(extracted)
                break

    if not chunks:
        # Fallback: inspect raw PDF bytes for Tj/TJ ops
        chunks = _extract_pdf_text_ops(raw_bytes)

    if not chunks:
        # Final safe printable ASCII fallback for simple uncompressed text PDFs
        ascii_runs = re.findall(rb"[A-Za-z0-9@._,+\-:/() ]{12,}", raw_bytes)
        filtered = [
            r.decode("latin-1", errors="ignore").strip()
            for r in ascii_runs
            if not re.search(rb"(Font|MediaBox|Catalog|Producer|Creator|FlateDecode|ObjStm|XRef|endobj|Type)", r)
        ]
        if filtered:
            chunks = filtered[:120]

    text = _normalize_whitespace("\n".join(chunks))
    if len(text) < 25:
        return (
            text,
            "This PDF appears to be scanned or image-based, so limited text was extracted. Please paste your resume text for the most accurate ATS analysis.",
        )
    return text, None


def _normalize_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
