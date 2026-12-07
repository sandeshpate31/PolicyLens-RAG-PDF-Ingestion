

import argparse
import csv
from pathlib import Path
import fitz

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "data" / "pdfs"
CANDIDATES = ROOT / "eval" / "gold_candidates.csv"
OUTPUT = ROOT / "eval" / "gold_review_pages.txt"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="Q01")
    parser.add_argument("--end", default="Q05")
    parser.add_argument("--top_n", type=int, default=5)
    args = parser.parse_args()

    with CANDIDATES.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    selected = [
        row for row in rows
        if args.start <= row["question_id"] <= args.end
        and int(row["candidate_rank"]) <= args.top_n
    ]

    output = []

    for row in selected:
        filename = row["candidate_filename"]
        pdf_path = PDF_DIR / filename
        page_no = int(row["candidate_page"])

        output.append("\n" + "=" * 90)
        output.append(
            f'{row["question_id"]} | Rank {row["candidate_rank"]} | '
            f'{filename} | Candidate page {page_no}'
        )
        output.append(f'Question: {row["question"]}')

        if not pdf_path.exists():
            output.append("ERROR: PDF NOT FOUND")
            continue

        try:
            with fitz.open(pdf_path) as doc:
                if page_no < 1 or page_no > len(doc):
                    output.append(
                        f"ERROR: Page {page_no} outside PDF range "
                        f"(1-{len(doc)})"
                    )
                    continue

                for p in range(max(1, page_no - 1),
                               min(len(doc), page_no + 1) + 1):
                    text = doc[p - 1].get_text("text").strip()
                    output.append(f"\n--- PDF PAGE {p} ---")
                    output.append(text if text else "[NO EXTRACTABLE TEXT]")

        except Exception as exc:
            output.append(f"ERROR: {exc}")

    OUTPUT.write_text("\n".join(output), encoding="utf-8")
    print(f"Review pages extracted: {len(selected)}")
    print(f"Saved: {OUTPUT}")


if __name__ == "__main__":
    main()

