"""Shared parsing, cleaning, chunking and configuration utilities."""
import hashlib
import re
from collections import Counter
from pathlib import Path

import pymupdf
import yaml


def config():
    return yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))


def file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def parse_pdf(path, cfg):
    """Extract page-level text. OCR is optional and only attempted for sparse pages."""
    pages = []
    with pymupdf.open(path) as pdf:
        for page_no, page in enumerate(pdf, 1):
            text = page.get_text("text", sort=True) or ""
            suspected = len(text.strip()) < int(cfg["parser"]["scanned_text_threshold"])
            ocr_used = False
            if suspected and cfg["parser"].get("enable_ocr", False):
                try:
                    import pytesseract
                    from PIL import Image
                    import io
                    command = cfg["parser"].get("tesseract_cmd", "")
                    if command:
                        pytesseract.pytesseract.tesseract_cmd = command
                    pix = page.get_pixmap(matrix=pymupdf.Matrix(2.5, 2.5), alpha=False)
                    image = Image.open(io.BytesIO(pix.tobytes("png")))
                    ocr_text = pytesseract.image_to_string(image)
                    if len(ocr_text.strip()) > len(text.strip()):
                        text = ocr_text
                        ocr_used = True
                except Exception as exc:
                    print(f"OCR unavailable for {Path(path).name}, page {page_no}: {exc}")
            pages.append({
                "page": page_no, "text": text, "ocr_used": ocr_used,
                "scanned_suspected": suspected,
            })
    return pages


def clean_pages(pages):
    """Conservative cleanup: remove repeated short edge lines only."""
    counts = Counter()
    edge_lines = []
    for page in pages:
        lines = [line.strip() for line in page["text"].splitlines() if line.strip()]
        edge_lines.append(lines)
        for line in set(lines[:2] + lines[-2:]):
            if len(line) < 100:
                counts[line] += 1
    threshold = max(3, int(len(pages) * 0.35))
    repeated = {line for line, count in counts.items() if count >= threshold}
    cleaned = []
    for page, lines in zip(pages, edge_lines):
        text = "\n".join(line for line in lines if line not in repeated)
        text = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        cleaned.append({**page, "clean_text": text})
    return cleaned


def fixed_chunks(pages, size=450, overlap=80):
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("Require size > overlap >= 0")
    words = [(word, page["page"]) for page in pages
             for word in page["clean_text"].split()]
    chunks, step = [], size - overlap
    for start in range(0, len(words), step):
        part = words[start:start + size]
        if not part:
            continue
        chunks.append({
            "text": " ".join(word for word, _ in part),
            "page_start": min(page_no for _, page_no in part),
            "page_end": max(page_no for _, page_no in part),
            "section_title": "Fixed-size chunk",
        })
        if start + size >= len(words):
            break
    return chunks


def structured_chunks(pages, max_words=550, min_words=80):
    """Heuristic paragraph/heading chunks; not a layout-aware table parser."""
    chunks, current, page_numbers = [], [], []
    section = "Document text"
    heading = re.compile(
        r"^(chapter\s+[ivx\d]+|(?:\d+(?:\.\d+)*[.)]?\s+)\S.*)$", re.I
    )

    def flush():
        nonlocal current, page_numbers
        if current:
            chunks.append({
                "text": "\n".join(current),
                "page_start": min(page_numbers),
                "page_end": max(page_numbers),
                "section_title": section,
            })
            current, page_numbers = [], []

    for page in pages:
        for paragraph in re.split(r"\n\s*\n", page["clean_text"]):
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            first = paragraph.splitlines()[0].strip()
            is_heading = len(first) < 120 and (
                heading.match(first) or
                (first.isupper() and len(first.split()) < 14)
            )
            if is_heading and len(" ".join(current).split()) >= min_words:
                flush()
                section = first[:160]
                continue
            if current and len(" ".join(current + [paragraph]).split()) > max_words:
                flush()
            current.append(paragraph)
            page_numbers.append(page["page"])
            if is_heading:
                section = first[:160]
    flush()
    return chunks
