# RAG Financial Document Analyst

A Python project for building a retrieval-augmented generation (RAG) system over annual reports from Indian listed companies. The current implementation focuses on extracting PDF text and checking its quality before indexing.

## What works today

- Extract text from a whole PDF or a selected page range.
- Save each page as a separate UTF-8 text file and record extraction metadata in `meta.json`.
- Compare PyMuPDF, pdfplumber, and pypdf on selected pages of the TCS FY25 annual report.
- Diagnose garbled characters and apply report-specific corrections to the extracted text.

## Quick start

Run these commands from the repository root with Python 3.11.

```bash
python -m venv .venv
```

Activate the virtual environment with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` in macOS or Linux.

```bash
python -m pip install -r requirements.txt
```

Save the TCS FY25 annual report as `data/raw/tcs_fy25.pdf`. Start by extracting pages 50–60.

```bash
python -m src.ingest.extract_pages --pdf data/raw/tcs_fy25.pdf --out data/processed/tcs_fy25 --company TCS --fy FY25 --pages 50-60
```

The output directory will contain `page_0050.txt` through `page_0060.txt` and `meta.json`. Page numbers are inclusive and follow the PDF file order. Existing page files are skipped on subsequent runs.

To process a different report, update the input path, output directory, company, and fiscal year. Some diagnostic and cleanup scripts use fixed paths and page selections for TCS FY25.

## Project layout

| Path | Purpose |
| --- | --- |
| `src/ingest/extract_pages.py` | Page-level PDF text extraction |
| `src/ingest/compare_extractors.py` | Compare text output across PDF libraries |
| `src/ingest/decode.py` | Apply report-specific character corrections |
| `src/ingest/validate_clean.py` | Check selected labels and values in cleaned text |
| `data/raw/` | Local copies of source PDFs |
| `data/processed/` | Extracted text, cleaned text, and diagnostic output |

Source PDFs and generated files under `data/` are excluded from Git.

## Roadmap

- Index extracted text in Qdrant and retrieve relevant report pages.
- Generate answers with citations to the source report and page.
- Evaluate retrieval and answer quality on financial questions.
- Serve the pipeline through FastAPI and add a React interface.
