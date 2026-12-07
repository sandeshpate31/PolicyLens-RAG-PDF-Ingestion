"""Evaluate retrieval against manually verified gold document/page ranges."""
import argparse
import csv
import os
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
from pipeline import config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", required=True)
    parser.add_argument("--collection", required=True)
    parser.add_argument("--top_k", type=int, default=10)
    args = parser.parse_args()
    if args.top_k < 10:
        raise SystemExit("Use --top_k 10 to calculate Recall@3, Recall@5 and Recall@10.")
    with open(args.questions, encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise SystemExit("questions.csv is empty.")
    required = ["question", "gold_doc_id", "gold_page_start", "gold_page_end"]
    missing = [row.get("question_id", "?") for row in rows
               if not all((row.get(key) or "").strip() for key in required)]
    if missing:
        raise SystemExit(
            "Gold source labels are not verified. Fill gold_doc_id and page ranges for: "
            + ", ".join(missing)
        )
    cfg = config()
    db = chromadb.PersistentClient(path=cfg["paths"]["index_dir"])
    collection = db.get_collection(args.collection)
    if collection.count() == 0:
        raise SystemExit("Collection is empty; ingest PDFs first.")
    model = SentenceTransformer(cfg["embedding"]["model_name"])
    logs, reciprocal_ranks = [], []
    hit_counts = {3: 0, 5: 0, 10: 0}

    for row in rows:
        vector = model.encode([row["question"]], normalize_embeddings=True).tolist()
        result = collection.query(
            query_embeddings=vector,
            n_results=min(args.top_k, collection.count()),
            include=["metadatas", "distances"],
        )
        gold_doc = row["gold_doc_id"].strip()
        gold_start, gold_end = int(row["gold_page_start"]), int(row["gold_page_end"])
        first_hit = None
        for rank, (metadata, distance) in enumerate(
            zip(result["metadatas"][0], result["distances"][0]), 1
        ):
            hit = (
                metadata["doc_id"] == gold_doc
                and int(metadata["page_end"]) >= gold_start
                and int(metadata["page_start"]) <= gold_end
            )
            if hit and first_hit is None:
                first_hit = rank
            logs.append({
                "question_id": row.get("question_id", ""),
                "question": row["question"], "rank": rank,
                "score": round(1 - float(distance), 6),
                "doc_id": metadata["doc_id"], "title": metadata["title"],
                "page_start": metadata["page_start"], "page_end": metadata["page_end"],
                "gold_doc_id": gold_doc, "gold_page_start": gold_start,
                "gold_page_end": gold_end, "gold_hit": hit,
                "chunking_strategy": metadata.get("strategy", ""),
            })
        reciprocal_ranks.append(1 / first_hit if first_hit else 0)
        for cutoff in hit_counts:
            if first_hit and first_hit <= cutoff:
                hit_counts[cutoff] += 1

    total = len(rows)
    metrics = [{
        "collection": args.collection, "questions": total,
        "recall_at_3": hit_counts[3] / total,
        "recall_at_5": hit_counts[5] / total,
        "recall_at_10": hit_counts[10] / total,
        "mrr": sum(reciprocal_ranks) / total,
    }]
    eval_dir = Path("eval")
    eval_dir.mkdir(exist_ok=True)
    log_path = eval_dir / f"retrieval_log_{args.collection}.csv"
    metric_path = eval_dir / f"metrics_{args.collection}.csv"
    for path, data in [(log_path, logs), (metric_path, metrics)]:
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    print(f"Questions: {total} | Collection: {args.collection}")
    for cutoff in (3, 5, 10):
        print(f"Recall@{cutoff}: {hit_counts[cutoff] / total:.4f}")
    print(f"MRR: {sum(reciprocal_ranks) / total:.4f}")
    print(f"Saved: {log_path}\nSaved: {metric_path}")


if __name__ == "__main__":
    main()
