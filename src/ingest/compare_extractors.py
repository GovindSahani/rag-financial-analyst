import sys
from io import BytesIO
from pathlib import Path

import pdfplumber
import pymupdf
from pypdf import PdfReader

if __package__:
    from .char_report import ALLOWED, PAGE_DIR
else:
    from char_report import ALLOWED, PAGE_DIR


PDF_PATH = Path("data/raw/tcs_fy25.pdf")
OUTPUT_DIR = PAGE_DIR / "compare"
PAGES = (56, 141, 308, 47)
EXTRACTORS = ("pymupdf", "pdfplumber", "pypdf")
COMPARE_ALLOWED = ALLOWED | {"ﬁ", "ﬀ"}


def count_suspicious(text: str) -> int:
    return sum(not " " <= char <= "~" and char not in COMPARE_ALLOWED for char in text)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    pdf_bytes = PDF_PATH.read_bytes()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"{'Page':>4}  {'PyMuPDF':>18}  {'pdfplumber':>18}  {'pypdf':>18}")

    with (
        pymupdf.open(stream=pdf_bytes) as mupdf,
        pdfplumber.open(BytesIO(pdf_bytes), pages=PAGES) as plumber,
        BytesIO(pdf_bytes) as stream,
    ):
        reader = PdfReader(stream)
        plumber_pages = {page.page_number: page for page in plumber.pages}
        for page_number in PAGES:
            index = page_number - 1
            texts = (
                mupdf[index].get_text(),
                plumber_pages[page_number].extract_text(),
                reader.pages[index].extract_text(),
            )
            cells = []
            for extractor, text in zip(EXTRACTORS, texts, strict=True):
                output_file = OUTPUT_DIR / f"{extractor}_page_{page_number:04d}.txt"
                output_file.write_text(text, encoding="utf-8", newline="")
                cells.append(f"{count_suspicious(text)} / {len(text)}")

            print(f"{page_number:>4}  " + "  ".join(f"{cell:>18}" for cell in cells))
            if page_number == 56:
                samples = [text.split("\n", 6)[:6] for text in texts]

    for extractor, lines in zip(EXTRACTORS, samples, strict=True):
        print(f"\n{extractor} | page 56")
        print("\n".join(lines))


if __name__ == "__main__":
    main()
