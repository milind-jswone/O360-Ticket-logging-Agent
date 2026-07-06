from __future__ import annotations

import base64
import csv
import io
import json
from pathlib import Path
from typing import Any


TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".log"}
PDF_EXTENSIONS = {".pdf"}


def extract_attachment_text(attachments: list[dict[str, Any]] | None) -> list[dict[str, str]]:
    results: list[dict[str, str]] = []
    for attachment in attachments or []:
        file_name = str(attachment.get("file_name") or attachment.get("name") or "attachment").strip()
        content_b64 = str(
            attachment.get("file_content_base64")
            or attachment.get("content_base64")
            or attachment.get("contentBytes")
            or ""
        ).strip()
        if not content_b64:
            continue
        text = ""
        try:
            raw = base64.b64decode(content_b64)
            text = _extract_text(file_name, raw)
        except Exception as exc:
            text = f"[Could not extract {file_name}: {exc}]"
        results.append({"file_name": file_name, "text": text[:12000]})
    return results


def _extract_text(file_name: str, raw: bytes) -> str:
    suffix = Path(file_name).suffix.lower()
    if suffix in PDF_EXTENSIONS:
        return _extract_pdf_text(raw)
    if suffix in TEXT_EXTENSIONS:
        return _extract_text_like(file_name, raw)
    return raw[:4000].decode("utf-8", errors="ignore").strip()


def _extract_pdf_text(raw: bytes) -> str:
    try:
        from pypdf import PdfReader
    except Exception as exc:
        raise RuntimeError("pypdf is required for PDF text extraction") from exc
    reader = PdfReader(io.BytesIO(raw))
    pages = []
    for page in reader.pages[:10]:
        pages.append(page.extract_text() or "")
    return "\n".join(pages).strip()


def _extract_text_like(file_name: str, raw: bytes) -> str:
    suffix = Path(file_name).suffix.lower()
    text = raw.decode("utf-8", errors="ignore").strip()
    if suffix == ".json":
        try:
            return json.dumps(json.loads(text), indent=2)[:12000]
        except json.JSONDecodeError:
            return text
    if suffix == ".csv":
        reader = csv.reader(io.StringIO(text))
        rows = [", ".join(row) for _, row in zip(range(50), reader)]
        return "\n".join(rows)
    return text
