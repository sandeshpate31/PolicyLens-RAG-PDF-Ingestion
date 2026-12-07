
"""Validate PolicyLens corpus and evaluation prerequisites."""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_csv(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def main():
    pdf_dir = ROOT / "data" / "pdfs"
    manifest_path = ROOT / "data" / "manifest.csv"
    questions_path = ROOT / "eval" / "questions.csv"
    audit_path = ROOT / "data" / "pdf_audit.csv"

    pdfs = sorted(pdf_dir.glob("*.pdf"))
    manifest = read_csv(manifest_path)
    questions = read_csv(questions_path)
    audit = read_csv(audit_path)

    pdf_names = {p.name for p in pdfs}
    manifest_names = {
        row.get("filename", "").strip()
        for row in manifest
    }

    missing_manifest = sorted(pdf_names - manifest_names)
    missing_pdf = sorted(manifest_names - pdf_names)

    required_gold = [
        "gold_doc_id",
        "gold_page_start",
        "gold_page_end",
    ]

    missing_gold = [
        row.get("question_id", "?")
        for row in questions
        if not all(
            (row.get(key) or "").strip()
            for key in required_gold
        )
    ]

    print("========== POLICYLENS VALIDATION ==========")
    print(f"PDF files: {len(pdfs)} (target 30-50)")
    print(f"Manifest rows: {len(manifest)}")
    print(f"PDF missing manifest: {missing_manifest}")
    print(f"Manifest missing PDF: {missing_pdf}")
    print(f"Evaluation questions: {len(questions)} (target 25)")
    print(f"Questions without gold labels: {missing_gold}")

    if audit:
        print("\nPDF audit:")
        print(
            "Scanned candidates:",
            sum(r.get("scanned_candidate") == "YES" for r in audit),
        )
        print(
            "Table candidates:",
            sum(r.get("table_candidate") == "YES" for r in audit),
        )
        print(
            "Two-column candidates:",
            sum(r.get("two_column_candidate") == "YES" for r in audit),
        )
        print(
            "Documents over 50 pages:",
            sum(r.get("pages_over_50") == "YES" for r in audit),
        )
    else:
        print("PDF audit missing. Run src/audit_corpus.py first.")

    problems = []

    if not 30 <= len(pdfs) <= 50:
        problems.append("PDF count must be between 30 and 50.")

    if pdf_names != manifest_names:
        problems.append("PDF folder and manifest filenames do not match.")

    if len(questions) != 25:
        problems.append("Exactly 25 evaluation questions are required.")

    if missing_gold:
        problems.append("Manually verify and fill gold document/page labels.")

    if not audit:
        problems.append("Run the PDF corpus audit.")

    if problems:
        print("\nPENDING:")
        for item in problems:
            print("-", item)
    else:
        print("\nBasic corpus and evaluation prerequisites passed.")
        print("Manual document-layout and gold-label verification is still required.")


if __name__ == "__main__":
    main()
