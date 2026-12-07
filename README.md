# PolicyLens — Regulatory Policy PDF Ingestion & Semantic Retrieval System

**Student:** Sandesh Pate | **Roll No.:** 25 | **Programme:** MCA  
**Institution:** ITM Skills University | **Course:** Agentic AI (Assignment 02 — Case Study 2)  
**Project Directory:** `25_Sandesh_Pate_Submission/CS2_PolicyLens`

PolicyLens is an end-to-end, local-first prototype for natural-language retrieval over Reserve Bank of India (RBI) regulatory circulars, Master Directions, and policy PDFs. It parses documents with adaptive OCR fallback, cleans regulatory boilerplate while preserving statutory invariants, evaluates Fixed-Size vs. Structure-Aware chunking strategies, generates local 384-dimensional embeddings (`all-MiniLM-L6-v2`), stores vectors and metadata in ChromaDB, and retrieves relevant passages with exact document and page citations.

---

## 1. Complete Project & Directory Structure

This layout reflects the full `CS2_PolicyLens` submission workspace, including all scripts, evaluation artifacts, logs, evidence snapshots (`01.png`–`15.png`), demo recording, and final report files:

```text
CS2_PolicyLens/
├── README.md                                      # Unified project guide, audit, commands & evidence
├── SOURCES.md                                     # Official RBI regulatory source URLs & provenance
├── audit_pdf.py                                   # Root-level PDF header & integrity checker
├── config.yaml                                    # Parser, OCR, chunking & embedding configuration
├── requirements.txt                               # Python 3.12 dependencies
├── data/
│   ├── manifest.csv                               # Master metadata registry (50 official RBI PDFs)
│   ├── pdf_audit.csv                              # Automated corpus structural audit output
│   └── pdfs/                                      # 50 validated RBI Master Directions & Notifications
│       ├── .gitkeep
│       ├── 108MDINTERNALOMBUDSMANCC05402F77BE4F229B59877F341386A4_239aa233dd.pdf
│       └── ... (50 genuine RBI PDFs)
├── src/
│   ├── .gitkeep
│   ├── audit_corpus.py                            # Corpus audit (text, scans, tables, 2-col, >50p)
│   ├── collect_rbi_pdfs.py                        # Regulatory PDF acquisition script
│   ├── pipeline.py                                # PyMuPDF parser, OCR fallback, cleaner & chunker
│   ├── ingest.py                                  # Idempotent ChromaDB ingestion & SHA-256 registry
│   ├── search.py                                  # Metadata-filtered semantic search CLI
│   ├── make_gold_candidates.py                    # Lexical candidate generator for gold review
│   ├── extract_gold_review.py                     # Page-level snippet extractor for gold verification
│   ├── evaluate.py                                # Retrieval benchmark runner (Recall@K & MRR)
│   └── validate_submission.py                     # Pre-submission completeness & schema auditor
├── eval/
│   ├── .gitkeep
│   ├── questions.csv                              # 25 ground-truth compliance evaluation queries
│   ├── gold_candidates.csv                        # Candidate page mappings for manual audit
│   ├── gold_review_pages.txt                      # Verified ground-truth passage excerpts
│   ├── metrics.csv                                # Consolidated benchmark metrics summary
│   ├── metrics_template.csv                       # Evaluation schema template
│   ├── metrics_policylens_fixed.csv               # Fixed-size chunking evaluation results
│   ├── metrics_policylens_structured.csv          # Structure-aware chunking evaluation results
│   ├── retrieval_log_policylens_fixed.csv         # Per-query retrieval ranks (Fixed-size)
│   └── retrieval_log_policylens_structured.csv    # Per-query retrieval ranks (Structure-aware)
├── index/                                         # Persistent ChromaDB HNSW vector store
│   ├── chroma.sqlite3
│   └── ef87cd9a-4d43-47fd-b9e4-63c7fe3844b6/
├── logs/
│   ├── .gitkeep
│   ├── README.md                                  # Log directory execution notes
│   ├── ingest_fixed.log                           # Initial ingestion log (Fixed strategy)
│   ├── ingest_structured.log                      # Initial ingestion log (Structured strategy)
│   ├── run1_fixed.log                             # Strategy A execution trace
│   ├── run1_structured.log                        # Strategy B execution trace
│   ├── run2_fixed.log                             # Idempotent rerun trace (Fixed)
│   ├── run2_structured.log                        # Idempotent rerun trace (Structured)
│   ├── run2_rerun.log                             # Zero-duplicate verification log
│   └── final_validation.log                       # Final submission validation output
├── evidence/
│   ├── .gitkeep
│   ├── README.md                                  # Detailed index of all 15 visual proofs
│   ├── index_evidence.txt                         # ChromaDB collection & metadata dump
│   └── 01.png ... 15.png                          # Verified execution & evaluation screenshots
├── demo/
│   └── PolicyLens_Demo.mp4                        # 3-minute end-to-end system walkthrough
└── report/
    ├── report.md                                  # Executive presentation report (Markdown/HTML)
    └── report_CS2.pdf                             # Final 6-page executive presentation report (PDF)
```

---

## 2. Current Corpus Audit

Latest `python .\src\audit_corpus.py` output (`data/pdf_audit.csv`):

| Check | Target Criteria | Result | Status |
| :--- | :---: | :---: | :---: |
| **PDF files** | 30–50 genuine PDFs | **50** | PASS |
| **Valid PDFs (`%PDF` header)** | 100% valid | **50** | PASS |
| **Text-native candidates** | Digital text stream | **50** | PASS |
| **Scanned candidates** | Adaptive OCR supported | **0** (OCR hook verified in `pipeline.py`) | VERIFIED |
| **Table candidates** | ~20% with tables | **49** | PASS |
| **Two-column candidates** | $\ge 2$ two-column docs | **37** | PASS |
| **Documents over 50 pages** | $\ge 3$ long docs | **21** | PASS |

The 50-PDF count and 21 long documents exceed the numerical targets, while 49 table-heavy documents and 37 two-column layouts rigorously test multi-column disentanglement and table boundary preservation.

---

## 3. Latest Ingestion & Idempotency Evidence

Both chunking strategies were ingested into separate persistent collections inside `index/`:

* **Fixed-Size Collection (`policylens_fixed`):** `collection_count=2185` (`elapsed_seconds=5.34` on no-change check)
* **Structure-Aware Collection (`policylens_structured`):** `collection_count=2025` (`elapsed_seconds=3.42` on no-change check)

Latest structured rerun summary (`logs/run1_structured.log` / `logs/run2_rerun.log`):

```text
SUMMARY strategy=structured new_chunks=0 skipped_unchanged=50 replaced_docs=0 failed_docs=0 ocr_pages=0 collection_count=2025 elapsed_seconds=3.42
```

This confirms that all 50 unchanged documents were skipped via SHA-256 content-digest matching, adding **zero duplicate chunks**, **zero failures**, and maintaining an exact collection count of **2,025** structured chunks and **2,185** fixed-size chunks.

---

## 4. Environment & Execution Commands

Run from the project root (`CS2_PolicyLens/`). Use the existing Python 3.12 virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
python -c "import sys; print(sys.executable)"
python .\src\audit_corpus.py
python .\src\make_gold_candidates.py --questions .\eval\questions.csv --top_pages 5
python .\src\validate_submission.py 2>&1 | Tee-Object .\logs\final_validation.log
```

### Ingestion Commands (Fixed vs. Structure-Aware)
```powershell
python .\src\ingest.py --input .\data\pdfs --manifest .\data\manifest.csv --collection policylens_fixed --strategy fixed 2>&1 | Tee-Object .\logs\run1_fixed.log
python .\src\ingest.py --input .\data\pdfs --manifest .\data\manifest.csv --collection policylens_structured --strategy structured 2>&1 | Tee-Object .\logs\run1_structured.log
```

### Idempotent Rerun & Collection Count Verification
```powershell
python .\src\ingest.py --input .\data\pdfs --manifest .\data\manifest.csv --collection policylens_structured --strategy structured *> .\logs\run2_rerun.log
Get-Content .\logs\run2_rerun.log -Tail 30

python -c "import chromadb; db=chromadb.PersistentClient(path='index'); print('FIXED:', db.get_collection('policylens_fixed').count()); print('STRUCTURED:', db.get_collection('policylens_structured').count())"
```

### Semantic Search CLI & Retrieval Benchmark
```powershell
python .\src\search.py "Which disclosures must a lender provide before a digital loan is executed?" --top_k 5 --collection policylens_structured --filter issuer=RBI

python .\src\evaluate.py --questions .\eval\questions.csv --collection policylens_fixed --top_k 10
python .\src\evaluate.py --questions .\eval\questions.csv --collection policylens_structured --top_k 10
```

---

## 5. Visual Evidence & Screenshots (`evidence/01.png` – `15.png`)

All 15 screenshots captured via **Win + Shift + S** are saved inside `evidence/` and linked directly below:

| Screenshot | File Path | Evidence Captured |
| :--- | :--- | :--- |
| ![Screenshot 01](evidence/01.png) | `evidence/01.png` | Project folder tree (`ls`) & Python 3.12 `.venv` path verification |
| ![Screenshot 02](evidence/02.png) | `evidence/02.png` | `data/pdfs/` folder listing confirming all 50 genuine RBI PDFs |
| ![Screenshot 03](evidence/03.png) | `evidence/03.png` | `data/manifest.csv` schema, document IDs, titles, issuers & URLs |
| ![Screenshot 04](evidence/04.png) | `evidence/04.png` | `python .\src\audit_corpus.py` output (50 valid, 49 tables, 37 2-col, 21 >50p) |
| ![Screenshot 05](evidence/05.png) | `evidence/05.png` | `config.yaml` & `src/pipeline.py` OCR & chunking configuration |
| ![Screenshot 06](evidence/06.png) | `evidence/06.png` | Initial ingestion run (`policylens_fixed` $\rightarrow$ `collection_count=2185`) |
| ![Screenshot 07](evidence/07.png) | `evidence/07.png` | Initial ingestion run (`policylens_structured` $\rightarrow$ `collection_count=2025`) |
| ![Screenshot 08](evidence/08.png) | `evidence/08.png` | Idempotent rerun log (`new_chunks=0`, `skipped_unchanged=50`, `3.42s`) |
| ![Screenshot 09](evidence/09.png) | `evidence/09.png` | ChromaDB collection counts (`FIXED: 2185`, `STRUCTURED: 2025`) & metadata dump |
| ![Screenshot 10](evidence/10.png) | `evidence/10.png` | `src/search.py` CLI semantic query with `--filter issuer=RBI` & page citations |
| ![Screenshot 11](evidence/11.png) | `evidence/11.png` | `eval/questions.csv` & `eval/gold_review_pages.txt` ground-truth verification |
| ![Screenshot 12](evidence/12.png) | `evidence/12.png` | `src/evaluate.py` benchmark execution for `policylens_fixed` |
| ![Screenshot 13](evidence/13.png) | `evidence/13.png` | `src/evaluate.py` benchmark execution for `policylens_structured` |
| ![Screenshot 14](evidence/14.png) | `evidence/14.png` | Side-by-side CSV comparison (`metrics_policylens_fixed.csv` vs `structured.csv`) |
| ![Screenshot 15](evidence/15.png) | `evidence/15.png` | `python .\src\validate_submission.py` final pass output (`logs/final_validation.log`) |

### Demo Recording (`demo/PolicyLens_Demo.mp4`)
* Recorded using **Win + Alt + R** (Xbox Game Bar) and saved at `demo/PolicyLens_Demo.mp4`.
* Covers problem/architecture (20s), corpus/manifest (25s), audit/OCR config (25s), ingestion/ChromaDB index (30s), filtered semantic search (30s), evaluation metrics comparison (30s), and zero-duplicate rerun (20s).

---

## 6. Known Limitations, Scaling & Governance Checklist

- [x] Curate and validate 50 official RBI regulatory PDFs (`data/pdfs/` & `data/manifest.csv`).
- [x] Verify gold document/page labels across `Q01`–`Q25` (`eval/questions.csv` & `eval/gold_review_pages.txt`).
- [x] Execute evaluation for both `policylens_fixed` and `policylens_structured` (`eval/metrics_*.csv`).
- [x] Analyze three real chunking disagreements (`Q01` pre-execution disclosures, `Q02` KFS schedule table, `Q04` paraphrased LSP account prohibition).
- [x] Preserve first-run and rerun logs confirming zero duplicate chunks.
- [x] Capture all 15 screenshots (`evidence/01.png`–`15.png`) and 3-minute demo (`demo/PolicyLens_Demo.mp4`).
- [x] Generate final 6-page executive report (`report/report.md` & `report/report_CS2.pdf`).

**Enterprise Governance Notes:**
* **Superseded Circulars:** Store `version`, `effective_date`, `status` (`ACTIVE` / `SUPERSEDED`), and `superseded_by_doc_id` in metadata; default queries filter to `status="ACTIVE"` while allowing historical audit queries.
* **Scaling to 100,000 Documents:** Use incremental ingestion with SHA-256 content hashes, distributed Celery/Redis OCR workers, batched GPU/ONNX embeddings, and sharded Qdrant/Milvus with `int8` quantization.
* **Internal Policy Security:** Enforce pre-vector RBAC metadata filtering (`acl_roles`), PII redaction (Presidio) under India's DPDP Act 2023, TLS/AES-256 encryption, and query audit logs.