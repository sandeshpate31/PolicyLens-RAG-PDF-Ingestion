import fitz
import csv
from pathlib import Path

pdf_folder = Path("data/pdfs")
results = []

for pdf_path in sorted(pdf_folder.glob("*.pdf")):
    try:
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        total_chars = 0
        empty_pages = 0

        for page in doc:
            text = page.get_text("text").strip()
            total_chars += len(text)
            if len(text) < 50:
                empty_pages += 1

        avg_chars = round(total_chars / max(total_pages, 1), 2)

        status = (
            "likely_scanned"
            if avg_chars < 50
            else "text_native_candidate"
        )

        results.append({
            "filename": pdf_path.name,
            "pages": total_pages,
            "total_characters": total_chars,
            "average_characters_per_page": avg_chars,
            "low_text_pages": empty_pages,
            "status": status
        })

        doc.close()

    except Exception as e:
        results.append({
            "filename": pdf_path.name,
            "pages": 0,
            "total_characters": 0,
            "average_characters_per_page": 0,
            "low_text_pages": 0,
            "status": f"error: {e}"
        })

with open("data/pdf_audit.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=results[0].keys())
    writer.writeheader()
    writer.writerows(results)

print("PDF AUDIT COMPLETED")
print("Total PDFs:", len(results))
print("Text-native candidates:", sum(r["status"] == "text_native_candidate" for r in results))
print("Likely scanned:", sum(r["status"] == "likely_scanned" for r in results))
print("Errors:", sum(r["status"].startswith("error") for r in results))
print("Report saved: data/pdf_audit.csv")
