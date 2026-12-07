"""Semantic search with optional metadata filter, e.g. --filter issuer=RBI."""
import argparse
import os
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
from pipeline import config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    parser.add_argument("--top_k", type=int, default=5)
    parser.add_argument("--collection", default="policylens_fixed")
    parser.add_argument("--filter", default="")
    args = parser.parse_args()
    if args.top_k < 1:
        raise SystemExit("--top_k must be at least 1")
    cfg = config()
    db = chromadb.PersistentClient(path=cfg["paths"]["index_dir"])
    try:
        collection = db.get_collection(args.collection)
    except Exception:
        raise SystemExit(f"Collection '{args.collection}' missing. Run ingestion first.")
    if collection.count() == 0:
        raise SystemExit("Collection is empty.")
    model = SentenceTransformer(cfg["embedding"]["model_name"])
    query_vector = model.encode([args.query], normalize_embeddings=True).tolist()
    where = None
    if args.filter:
        if "=" not in args.filter:
            raise SystemExit("--filter format: field=value (example: issuer=RBI)")
        key, value = args.filter.split("=", 1)
        if key not in {"issuer", "doc_id", "strategy"}:
            raise SystemExit("Allowed filter fields: issuer, doc_id, strategy")
        where = {key: value}
    results = collection.query(
        query_embeddings=query_vector,
        n_results=min(args.top_k, collection.count()),
        where=where,
        include=["documents", "metadatas", "distances"],
    )
    docs = results["documents"][0]
    if not docs:
        print("No matching records.")
        return
    for rank, (document, metadata, distance) in enumerate(
        zip(docs, results["metadatas"][0], results["distances"][0]), 1
    ):
        score = 1 - float(distance)
        print(
            f"{rank}. score={score:.4f} | {metadata['title']} | "
            f"{metadata['issuer']} | pages {metadata['page_start']}-"
            f"{metadata['page_end']} | {metadata['section_title']}"
        )
        print(f"   {metadata.get('url', '')}")
        print(f"   {document[:200].replace(chr(10), ' ')}...\n")


if __name__ == "__main__":
    main()
