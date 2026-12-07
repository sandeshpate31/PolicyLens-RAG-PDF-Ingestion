
"""Audit PDF corpus and create review candidates."""

import csv
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "data" / "pdfs"
OUT = ROOT / "data" / "pdf_audit.csv"

DATE_PATTERN = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|"
    r"September|October|November|December)\s+\d{1,2},?\s+\d{4}\b",
    re.IGNORECASE,
)

NUMBER_PATTERN = re.compile(r"\d+(?:\.\d+)?%?")


def inspect_pdf(path):
    result = {
        "filename": path.name,
        "page_count": 0,
        "total_text_chars": 0,
        "sparse_pages": 0,
        "text_native_candidate": "NO",
        "scanned_candidate": "NO",
        "table_candidate": "NO",
        "two_column_candidate": "NO",
        "pages_over_50": "NO",
        "title_candidate": "",
        "date_candidate": "",
        "review_status": "MANUAL REVIEW REQUIRED",
        "error": "",
    }

    try:
        with pymupdf.open(path) as doc:
            result["page_count"] = len(doc)
            all_text = []
            sparse_pages = 0
            table_pages = 0
            two_column_pages = 0

            for page in doc:
                text = page.get_text("text", sort=True).strip()
                all_text.append(text)

                if len(text) < 50:
                    sparse_pages += 1

                # Table candidate: repeated numeric/tabular patterns.
                lines = [line.strip() for line in text.splitlines() if line.strip()]
                numeric_lines = sum(
                    len(NUMBER_PATTERN.findall(line)) >= 3
                    for line in lines
                )
                if numeric_lines >= 3 or text.lower().count("table ") >= 1:
                    table_pages += 1

                # Two-column candidate based on text-block positions.
                width = page.rect.width
                blocks = [
                    b for b in page.get_text("blocks")
                    if len(b) >= 5 and str(b[4]).strip()
                ]
                left = sum(b[2] <= width * 0.48 for b in blocks)
                right = sum(b[0] >= width * 0.52 for b in blocks)

                if left >= 2 and right >= 2:
                    two_column_pages += 1

            combined = "\n".join(all_text)
            total_chars = sum(len(text) for text in all_text)

            result["total_text_chars"] = total_chars
            result["sparse_pages"] = sparse_pages

            if total_chars > 0 and sparse_pages < max(1, len(doc) * 0.1):
                result["text_native_candidate"] = "YES"

            if sparse_pages >= max(1, len(doc) * 0.1):
                result["scanned_candidate"] = "YES"

            if table_pages:
                result["table_candidate"] = "YES"

            if two_column_pages:
                result["two_column_candidate"] = "YES"

            if len(doc) > 50:
                result["pages_over_50"] = "YES"

            first_page_lines = [
                line.strip()
                for line in all_text[0].splitlines()
                if line.strip()
            ] if all_text else []

            title_lines = [
                line for line in first_page_lines
                if any(word in line.lower() for word in (
                    "directions", "guidelines", "master direction",
                    "circular", "notification", "regulations"
                ))
            ]

            result["title_candidate"] = (
                title_lines[0][:250] if title_lines else
                (first_page_lines[0][:250] if first_page_lines else "")
            )

            date_match = DATE_PATTERN.search(combined[:5000])
            if date_match:
                result["date_candidate"] = date_match.group(0)

    except Exception as exc:
        result["error"] = str(exc)

    return result


def main():
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(PDF_DIR.glob("*.pdf"))

    fields = [
        "filename", "page_count", "total_text_chars", "sparse_pages",
        "text_native_candidate", "scanned_candidate", "table_candidate",
        "two_column_candidate", "pages_over_50", "title_candidate",
        "date_candidate", "review_status", "error",
    ]

    results = [inspect_pdf(path) for path in pdfs]

    with OUT.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)

    print("========== PDF CORPUS AUDIT ==========")
    print("PDF files:", len(results))
    print("Valid PDFs:", sum(not r["error"] for r in results))
    print("Text-native candidates:", sum(
        r["text_native_candidate"] == "YES" for r in results
    ))
    print("Scanned candidates:", sum(
        r["scanned_candidate"] == "YES" for r in results
    ))
    print("Table candidates:", sum(
        r["table_candidate"] == "YES" for r in results
    ))
    print("Two-column candidates:", sum(
        r["two_column_candidate"] == "YES" for r in results
    ))
    print("Documents over 50 pages:", sum(
        r["pages_over_50"] == "YES" for r in results
    ))
    print("Audit saved:", OUT)


if __name__ == "__main__":
    main()
