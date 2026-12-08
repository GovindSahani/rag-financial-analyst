import argparse
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

import pymupdf as fitz


def parse_page_range(value: str) -> tuple[int, int]:
    match = re.fullmatch(r"([0-9]+)-([0-9]+)", value)
    if match is None:
        raise argparse.ArgumentTypeError("use start-end, for example 50-60")

    start, end = map(int, match.groups())
    if not 1 <= start <= end:
        raise argparse.ArgumentTypeError("expected 1 <= start <= end")
    return start, end


def write_text(path: Path, content: str) -> None:
    # Publish the file only after writing it so reruns can skip it safely.
    temporary = NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
    )
    temporary_path = Path(temporary.name)
    try:
        with temporary:
            temporary.write(content)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract PDF text into one file per page.")
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--company", required=True)
    parser.add_argument("--fy", required=True)
    parser.add_argument("--pages", type=parse_page_range, help="inclusive 1-indexed range")
    args = parser.parse_args()

    if not Path(args.pdf).is_file():
        parser.error(f"PDF file does not exist: {args.pdf}")

    written = skipped = empty = 0
    with fitz.open(args.pdf) as document:
        page_count = document.page_count
        start, end = args.pages or (1, page_count)
        if end > page_count:
            parser.error(f"--pages ends at {end}, but the PDF has {page_count} pages")

        args.out.mkdir(parents=True, exist_ok=True)
        for page_number in range(start, end + 1):
            page_path = args.out / f"page_{page_number:04d}.txt"
            if page_path.is_file():
                skipped += 1
                continue

            content = document[page_number - 1].get_text("text")
            write_text(page_path, content)
            written += 1
            if not content.strip():
                empty += 1

        metadata = {
            "company": args.company,
            "fiscal_year": args.fy,
            "source_pdf": args.pdf,
            "page_count": page_count,
        }
        write_text(args.out / "meta.json", json.dumps(metadata, indent=2) + "\n")

    print(f"Pages written: {written}, pages skipped: {skipped}, pages with empty text: {empty}")


if __name__ == "__main__":
    main()
