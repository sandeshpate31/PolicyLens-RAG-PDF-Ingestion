# Logs folder

`ingest.py` writes `ingest_fixed.log` and `ingest_structured.log` when each strategy runs. Preserve console output from the first full run and the second unchanged rerun. The second run should log `SKIP_UNCHANGED` for every unchanged source PDF.
