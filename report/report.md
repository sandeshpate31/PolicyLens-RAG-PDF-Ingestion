# PolicyLens — Pending Work Completion Runbook

**Student:** Sandesh Pate  
**Roll No.:** 25  
**Course:** MCA  
**Project:** CS2_PolicyLens  
**Date:** 11 November 2026

> This is an execution guide and report-preparation template, not a claim that the pending experiments have already passed. Run the commands, preserve the real outputs, and only then fill measured values into the final report.

## 0. Open the project and create evidence folders

Open PowerShell and run:

```powershell
cd "D:\ITM PYTHON\Agentic AI\assignment-02\25_Sandesh_Pate_Submission\CS2_PolicyLens"

New-Item -ItemType Directory -Force data\pdfs, logs, evidence, demo, report, eval | Out-Null

# Confirm Python points to this project's venv
.\.venv\Scripts\Activate.ps1
python -c "import sys; print(sys.executable)"
```

The printed path must end in:

```text
CS2_PolicyLens\.venv\Scripts\python.exe
```

If the venv executable does not exist, recreate it:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

Then install the project's declared dependencies (do not guess a replacement dependency list):

```powershell
if (Test-Path .\requirements.txt) { python -m pip install -r .\requirements.txt }
if (Test-Path .\src\requirements.txt) { Write-Host "Check src\requirements.txt and install it only if this is the project's declared requirements file." }
```

Check imports:

```powershell
python -c "import fitz, chromadb, sentence_transformers, pandas, yaml; print('Core imports OK')"
```

## 1. OCR — install, configure and test

The previous status review said OCR was disabled. First inspect the existing configuration and code so you do not create a second OCR implementation unnecessarily:

```powershell
Get-ChildItem -Recurse -File | Select-String -Pattern "ocr|tesseract|pytesseract|easyocr|ocr_enabled"
```

Check whether Tesseract is already installed:

```powershell
where.exe tesseract
tesseract --version
```

If it is not installed and you use Windows Package Manager:

```powershell
winget install --id UB-Mannheim.TesseractOCR -e
```

Close and reopen PowerShell, then verify:

```powershell
where.exe tesseract
tesseract --version
```

Install Python wrapper only if the project's OCR implementation uses it:

```powershell
python -m pip install pytesseract pillow
```

If Tesseract is not discoverable automatically, set the path for this PowerShell session (adjust only if your installation path differs):

```powershell
$env:TESSERACT_CMD = "C:\Program Files\Tesseract-OCR\tesseract.exe"
```

**Important:** Installing Tesseract does not automatically enable OCR in PolicyLens. The project's parser must detect pages with little/no extracted text, render those pages to images, call the OCR engine, and retain the original PDF page number. Inspect the configuration key and implementation before changing it. Do not invent a config key. Test one known scanned PDF/page and save the extracted text plus a manual quality note in `evidence\ocr_test.txt`.

## 2. Collect and validate the PDF corpus

The instructor brief specifies 30–50 publicly shareable PDFs, approximately 60% text-native, 20% scanned and 20% with important tables; at least 3 PDFs over 50 pages and 2 two-column layouts.

Place only genuine PDF files in:

```text
data\pdfs\
```

Use official/public sources and record the source URL and public-use status. Do not include CAPTCHA pages or HTML files renamed with `.pdf`.

Check the file count:

```powershell
$pdfs = Get-ChildItem .\data\pdfs -File -Filter *.pdf
"PDF count: $($pdfs.Count)"
```

Check PDF signatures (valid PDF starts with `%PDF`):

```powershell
Get-ChildItem .\data\pdfs -Filter *.pdf | ForEach-Object {
    $bytes = [System.IO.File]::ReadAllBytes($_.FullName)
    $header = [System.Text.Encoding]::ASCII.GetString($bytes[0..3])
    [PSCustomObject]@{ File = $_.Name; Header = $header; ValidPDFHeader = ($header -eq "%PDF") }
} | Format-Table -AutoSize
```

Inspect page counts with PyMuPDF:

```powershell
@'
from pathlib import Path
import fitz
for path in sorted(Path("data/pdfs").glob("*.pdf")):
    try:
        with fitz.open(path) as doc:
            print(f"{path.name}\t{len(doc)} pages")
    except Exception as exc:
        print(f"ERROR\t{path.name}\t{exc}")
'@ | python -
```

## 3. Complete manifest.csv

First inspect the existing file; do not overwrite it until you know its required column names:

```powershell
Get-Content .\data\manifest.csv -TotalCount 10
```

The instructor brief asks for title, issuer, issue date and URL. For reproducibility, also record filename, page count and PDF type. A suggested header is:

```csv
doc_id,filename,title,issuer,issue_date,source_url,page_count,pdf_type,public_source_checked
```

Use `pdf_type` values such as `text_native`, `scanned`, or `tables`. If your Python code expects different column names, keep the code's schema and map these fields to it; do not blindly replace the existing header.

After filling the manifest, compare its records with the PDF folder:

```powershell
python -c "import pandas as pd; d=pd.read_csv('data/manifest.csv'); print('Rows:',len(d)); print('Columns:',list(d.columns)); print(d.head())"
```

Check that every corpus PDF has exactly one manifest record and that every manifest filename exists.

## 4. Inspect the actual command-line interface

The assignment brief shows this example interface:

```powershell
python ingest.py --input data/pdfs --manifest data/manifest.csv --collection policylens_v1
python search.py "cash disbursement limit for secured loans" --top_k 5 --filter issuer=RBI
```

But the current project status mentions `src/ingest.py` and `search.py`; your local implementation may expose different options. Discover the real CLI before running:

```powershell
python .\src\ingest.py --help
python .\search.py --help
python .\src\evaluate.py --help
```

If a root-level `ingest.py` exists, inspect that too:

```powershell
if (Test-Path .\ingest.py) { python .\ingest.py --help }
```

Use the command and arguments actually shown by `--help`. Do not run a guessed command if the script's interface differs.

## 5. Run ingestion and save logs

After the corpus and manifest are valid, run the ingestion command discovered in Step 4. For the interface shown in the instructor brief:

```powershell
python .\ingest.py --input .\data\pdfs --manifest .\data\manifest.csv --collection policylens_v1 2>&1 | Tee-Object .\logs\run1.log
```

If the project uses `src\ingest.py`, replace the script path with that path and use its actual arguments.

Save a summary showing:
- files discovered, processed, skipped and failed;
- pages parsed and OCR pages;
- chunks created;
- embeddings generated;
- vector collection name and final count;
- elapsed time and any errors.

Do not report success solely because the command exits; inspect the ChromaDB collection and sample records.

## 6. Prove idempotent re-run

Run the exact same ingestion command again without changing any PDFs or manifest:

```powershell
python .\ingest.py --input .\data\pdfs --manifest .\data\manifest.csv --collection policylens_v1 2>&1 | Tee-Object .\logs\run2_rerun.log
```

Use the actual script path/arguments from `--help`. Compare collection counts before and after. The second run should add zero duplicate chunks. Save the before/after counts and log. If duplicates appear, fix the hash/upsert identity logic before claiming idempotency.

Also test an updated/superseded document in a separate test collection or controlled copy, so the production collection is not accidentally corrupted.

## 7. Prepare and validate 25 evaluation questions

Inspect the existing evaluation file and evaluator schema:

```powershell
Get-Content .\eval\questions.csv -TotalCount 12
python .\src\evaluate.py --help
```

The instructor requires 25 realistic questions. Each row must identify the gold document and gold page(s). At least 5 questions must require a table value and at least 5 must be phrased differently from the source wording.

A suggested logical schema (adapt to the actual evaluator) is:

```csv
question_id,question,gold_doc_id,gold_page_start,gold_page_end,question_type
```

Use `question_type` values such as `table`, `paraphrase`, and `standard`. Verify every gold page by opening the original PDF. Do not infer gold pages from the search output, because that would bias evaluation.

## 8. Run both chunking strategies and calculate metrics

Run the same 25 questions twice:
1. fixed-size chunking (the status review reports 450 tokens with 80 overlap);
2. structure-aware chunking (heading/clause-aware, within the instructor's 300–800 token target).

Keep parser, corpus, embedding model and query set the same. Change only the chunking strategy. Use separate collection names (for example `policylens_fixed` and `policylens_structured`) so the two runs do not overwrite one another.

Use the actual configuration keys and evaluation CLI from your project. Save:
- per-question retrieved doc IDs and page ranges;
- similarity scores/ranks;
- Recall@3, Recall@5, Recall@10;
- MRR;
- three questions where the strategies disagree and an explanation.

Do not make up metric values. If the current evaluator does not calculate these metrics, update it only after reviewing its existing code and data schema.

## 9. Capture screenshots

Create the evidence folder:

```powershell
New-Item -ItemType Directory -Force .\evidence | Out-Null
```

Capture genuine screenshots of:
1. PDF corpus folder and file count;
2. manifest rows/columns;
3. OCR test showing scanned-page extracted text;
4. first ingestion terminal output and collection count;
5. second ingestion output showing zero new duplicates;
6. sample ChromaDB records with metadata;
7. search result showing title, page range, section and score;
8. evaluation metrics for both chunking strategies.

Windows screenshot shortcuts:
- `Win + Shift + S` — select an area; save/paste the capture into `evidence`.
- `Win + PrtScn` — save full-screen capture to Pictures\Screenshots.

Use descriptive names such as `01_corpus.png`, `02_manifest.png`, `03_ocr_test.png`, `04_ingestion_run1.png`, `05_rerun_zero_duplicates.png`, `06_index_metadata.png`, `07_search_result.png`, `08_metrics_comparison.png`.

## 10. Record the 3-minute demo video

Create the demo folder:

```powershell
New-Item -ItemType Directory -Force .\demo | Out-Null
```

Suggested 3-minute recording plan:
- 0:00–0:20 — show project structure and explain the business problem.
- 0:20–0:50 — show corpus folder and manifest.
- 0:50–1:20 — show OCR test and parsed page output.
- 1:20–1:50 — run/show ingestion and ChromaDB collection.
- 1:50–2:20 — run a filtered search; point out document title and page citation.
- 2:20–2:50 — show fixed vs structured retrieval metrics and one disagreement.
- 2:50–3:00 — show rerun log with zero duplicates and close.

Windows Xbox Game Bar:
1. Open the terminal/editor and prepare the demo screens.
2. Press `Win + Alt + R` to start recording.
3. Press `Win + Alt + R` again to stop.
4. Check `Videos\Captures`; rename the recording to `PolicyLens_Demo.mp4`.
5. Copy it into the project's `demo\` folder.

If Game Bar does not capture the terminal, use Windows Snipping Tool's screen-recording option or another approved screen recorder. Do not show API keys, passwords, private documents or personal data.

A local recording is not automatically a shareable URL. Upload the MP4 to the institution's LMS, OneDrive or Google Drive, then set the required viewer permission and copy the actual share link. Do not write a made-up link in the report.

## 11. Final report — fill only after experiments

The instructor asks for a 5–7 page `report_CS2.pdf`. Use this structure:
1. Problem and objective.
2. Architecture diagram and pipeline stages.
3. Corpus profile and parser/OCR design.
4. Chunking and embedding/index decisions.
5. Evaluation method and measured results table.
6. Failure analysis, three strategy disagreements and limitations.
7. Scaling, versioning, access control and conclusion.

Results table to fill from real run outputs:

| Measurement | Fixed-size | Structure-aware |
|---|---:|---:|
| Recall@3 | Pending measurement | Pending measurement |
| Recall@5 | Pending measurement | Pending measurement |
| Recall@10 | Pending measurement | Pending measurement |
| MRR | Pending measurement | Pending measurement |
| Ingestion time | Pending measurement | Pending measurement |
| Index size | Pending measurement | Pending measurement |

Include actual corpus count, OCR page count, failed/skipped file count, rerun duplicate count, query latency and embedding cost or local-model cost explanation. Explain how parsing affected tables, scans and columns. Discuss design changes at 100,000 documents, superseded/withdrawn circulars, and access control for internal policy documents.

## 12. Final output folder

```text
CS2_PolicyLens/
├── data/
│   ├── pdfs/
│   └── manifest.csv
├── src/
│   ├── ingest.py
│   ├── search.py
│   └── evaluate.py
├── eval/
│   ├── questions.csv
│   ├── metrics.csv
│   └── retrieval_log.csv
├── logs/
│   ├── run1.log
│   └── run2_rerun.log
├── evidence/
│   ├── 01_corpus.png
│   ├── 02_manifest.png
│   ├── 03_ocr_test.png
│   ├── 04_ingestion_run1.png
│   ├── 05_rerun_zero_duplicates.png
│   ├── 06_index_metadata.png
│   ├── 07_search_result.png
│   └── 08_metrics_comparison.png
├── demo/
│   └── PolicyLens_Demo.mp4
├── report/
│   ├── report_CS2.md
│   └── report_CS2.pdf
├── README.md
└── requirements.txt
```

## 13. What to upload for a final project-specific completion pass

Upload the latest project ZIP (exclude `.venv`, large model caches and secrets) or at minimum:
- `src/` and any root-level scripts;
- config files and `requirements.txt`;
- `data/manifest.csv` and `eval/questions.csv`;
- current logs and any existing metrics;
- a file listing of `data/pdfs/` (PDFs can be supplied separately if size permits).

Once the actual code and measured outputs are available, the final report can be completed accurately. The screenshot and video share links must come from your actual captured files and chosen hosting platform.
