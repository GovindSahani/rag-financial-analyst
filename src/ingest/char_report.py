import json
from collections import Counter
from pathlib import Path


PAGE_DIR = Path("data/processed/tcs_fy25")
ALLOWED = frozenset("₹–—’‘“”•●©®™°×✓\n\t")


def main() -> None:
    page_files = sorted(PAGE_DIR.glob("page_*.txt"))
    if not page_files:
        raise SystemExit(f"No extracted page files found in {PAGE_DIR}")

    totals = Counter()
    pages_affected = Counter()
    examples = {}
    page_counts = []

    for page_file in page_files:
        page_number = int(page_file.stem.removeprefix("page_"))
        with page_file.open(encoding="utf-8", newline="") as stream:
            page_text = stream.read()
        counts = Counter(
            char for char in page_text if not " " <= char <= "~" and char not in ALLOWED
        )
        totals.update(counts)
        pages_affected.update(counts.keys())
        page_counts.append({"page": page_number, "count": counts.total()})

        for char in counts:
            if char not in examples:
                index = page_text.index(char)
                context = page_text[max(0, index - 10) : index + 11]
                examples[char] = {
                    "page": page_number,
                    "context": context.replace("\n", "").replace("\r", ""),
                }

    characters = [
        {
            "character": char,
            "code_point": f"U+{ord(char):04X}",
            "count": count,
            "pages_affected": pages_affected[char],
            "example": examples[char],
        }
        for char, count in sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    ]
    top_pages = sorted(page_counts, key=lambda page: (-page["count"], page["page"]))[:15]
    report = {"suspicious_characters": characters, "top_pages": top_pages}
    (PAGE_DIR / "char_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"{'Char':<12} {'Code point':<12} {'Count':>7} {'Pages affected':>14}")
    for entry in characters[:25]:
        char = entry["character"]
        label = char if char.isprintable() else ascii(char)[1:-1]
        print(
            f"{label:<12} {entry['code_point']:<12} "
            f"{entry['count']:>7} {entry['pages_affected']:>14}"
        )

    print(f"\n{'Page':>4} {'Count':>7}")
    for page in top_pages:
        print(f"{page['page']:>4} {page['count']:>7}")


if __name__ == "__main__":
    main()
