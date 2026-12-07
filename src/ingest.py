
"""Ingest PDF files into a persistent ChromaDB collection."""

import argparse
import csv
import logging
import os
import sys
import time
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pipeline import (
    config,
    file_hash,
    parse_pdf,
    clean_pages,
    fixed_chunks,
    structured_chunks,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--collection", required=True)
    parser.add_argument(
        "--strategy",
        choices=["fixed", "structured"],
        required=True,
    )
    args = parser.parse_args()

    start_time = time.time()
    cfg = config()

    log_dir = Path(cfg["paths"]["log_dir"])
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        filename=log_dir / f"ingest_{args.strategy}.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        force=True,
    )

    manifest_path = Path(args.manifest)
    if not manifest_path.exists():
        raise SystemExit(f"Manifest not found: {manifest_path}")

    with manifest_path.open(
        encoding="utf-8-sig", newline=""
    ) as handle:
        reader = csv.DictReader(handle)
        required = {
            "filename", "title", "issuer", "issue_date", "url"
        }

        if not required.issubset(reader.fieldnames or []):
            raise SystemExit(
                f"Manifest must contain: {sorted(required)}"
            )

        manifest = {
            row["filename"]: row
            for row in reader
            if row.get("filename")
        }

    input_dir = Path(args.input)
    pdfs = sorted(input_dir.glob("*.pdf"))

    if not pdfs:
        raise SystemExit("No PDF files found in data/pdfs.")

    missing = [pdf.name for pdf in pdfs if pdf.name not in manifest]
    if missing:
        raise SystemExit(
            "These PDFs are missing from manifest.csv:\n"
            + "\n".join(missing)
        )

    db = chromadb.PersistentClient(
        path=cfg["paths"]["index_dir"]
    )

    collection = db.get_or_create_collection(
        args.collection,
        metadata={"hnsw:space": "cosine"},
    )

    print("Loading embedding model...")
    model = SentenceTransformer(cfg["embedding"]["model_name"])

    added = skipped = replaced = failed = 0
    total_chunks = 0
    total_ocr_pages = 0

    for number, pdf in enumerate(pdfs, start=1):
        print(f"\n[{number}/{len(pdfs)}] {pdf.name}")

        try:
            row = manifest[pdf.name]
            digest = file_hash(pdf)
            doc_id = pdf.stem

            old = collection.get(
                where={"doc_id": doc_id},
                include=["metadatas"],
            )

            unchanged = bool(old["metadatas"]) and all(
                item.get("source_hash") == digest
                and item.get("strategy") == args.strategy
                for item in old["metadatas"]
            )

            if unchanged:
                skipped += 1
                logging.info("SKIP_UNCHANGED %s", pdf.name)
                print("SKIP_UNCHANGED")
                continue

            # Parse and prepare new chunks before deleting old records.
            parsed_pages = parse_pdf(pdf, cfg)
            total_ocr_pages += sum(
                1 for page in parsed_pages if page["ocr_used"]
            )

            pages = clean_pages(parsed_pages)

            if args.strategy == "fixed":
                chunks = fixed_chunks(
                    pages,
                    cfg["chunking"]["fixed_words"],
                    cfg["chunking"]["fixed_overlap"],
                )
            else:
                chunks = structured_chunks(
                    pages,
                    cfg["chunking"]["structured_max_words"],
                    cfg["chunking"]["structured_min_words"],
                )

            chunks = [
                chunk for chunk in chunks
                if chunk["text"].strip()
            ]

            if not chunks:
                failed += 1
                logging.error("NO_TEXT %s", pdf.name)
                print("FAILED: no extractable text")
                continue

            texts = [chunk["text"] for chunk in chunks]

            vectors = model.encode(
                texts,
                batch_size=cfg["embedding"]["batch_size"],
                normalize_embeddings=True,
                show_progress_bar=False,
            ).tolist()

            ids = []
            metadatas = []

            for index, chunk in enumerate(chunks):
                ids.append(
                    f"{doc_id}_{digest[:12]}_"
                    f"{args.strategy}_{index:05d}"
                )

                metadatas.append({
                    "doc_id": doc_id,
                    "filename": pdf.name,
                    "title": row.get("title") or doc_id,
                    "issuer": row.get("issuer") or "Unknown",
                    "issue_date": row.get("issue_date") or "",
                    "url": row.get("url") or "",
                    "page_start": int(chunk["page_start"]),
                    "page_end": int(chunk["page_end"]),
                    "section_title": (
                        chunk["section_title"][:200]
                    ),
                    "source_hash": digest,
                    "strategy": args.strategy,
                })

            # Delete previous version only after new data is prepared.
            if old["ids"]:
                collection.delete(where={"doc_id": doc_id})
                replaced += 1

            batch_size = 500

            for start in range(0, len(ids), batch_size):
                end = start + batch_size
                collection.upsert(
                    ids=ids[start:end],
                    documents=texts[start:end],
                    embeddings=vectors[start:end],
                    metadatas=metadatas[start:end],
                )

            added += len(ids)
            total_chunks += len(ids)

            logging.info(
                "INGESTED %s chunks=%d pages=%d ocr_pages=%d",
                pdf.name,
                len(ids),
                len(pages),
                sum(1 for p in parsed_pages if p["ocr_used"]),
            )

            print(
                f"INGESTED: {len(ids)} chunks | "
                f"{len(pages)} pages | "
                f"OCR pages: "
                f"{sum(1 for p in parsed_pages if p['ocr_used'])}"
            )

        except Exception:
            failed += 1
            logging.exception("FAILED %s", pdf.name)
            print("FAILED. Check logs for the full traceback.")

    elapsed = round(time.time() - start_time, 2)

    summary = (
        f"SUMMARY strategy={args.strategy} "
        f"new_chunks={added} "
        f"skipped_unchanged={skipped} "
        f"replaced_docs={replaced} "
        f"failed_docs={failed} "
        f"ocr_pages={total_ocr_pages} "
        f"collection_count={collection.count()} "
        f"elapsed_seconds={elapsed}"
    )

    logging.info(summary)
    print("\n" + summary)


if __name__ == "__main__":
    main()
