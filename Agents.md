# Project: RAG financial document analyst (Indian listed company annual reports)

## Working rules
- Do ONLY the task given in the prompt. No refactors, extra features, or "nice to have" additions.
- Never open, cat, or print PDFs or anything in data/. Use code to process them.
- Never print more than 30 lines of any output. Use head/tail or summaries.
- Do not read files you don't need. Check the "Files" list in the task first.
- Don't write tests, docs, or README unless the task asks for it.
- Test on a small sample (pages 50-60 of one report) before any full run.
- Stop as soon as the "Done when" condition is met, then give a 5-line summary: what changed, how to run it, what's next.
- If something is ambiguous, pick the simplest option and note it in the summary. Do not ask multiple questions.

## Stack
Python 3.11, PyMuPDF, pdfplumber, Qdrant (local mode), FastAPI, React (later). Config in configs/*.yaml. Secrets via .env only.

## Layout
data/raw/{company}_{fy}.pdf | data/processed/{company}_{fy}/ | src/ingest | src/index | src/retrieve | src/generate | src/eval | configs/ | eval/golden.jsonl | runs/