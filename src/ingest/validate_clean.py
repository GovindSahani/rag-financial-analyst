import sys
from pathlib import Path


CLEAN_DIR = Path(__file__).resolve().parents[2] / "data/processed/tcs_fy25/clean"
VALUES = ("6,07,979", "48,797", "48,553", "3,962", "9,642", "2,59,286", "2,24,495")
LABELS = ("Total income", "Other income")


def page_number(path: Path) -> int:
    return int(path.stem.removeprefix("page_"))


def main() -> None:
    value_pages = {value: [] for value in VALUES}
    examples = {}
    income_matches = {label: [] for label in LABELS}

    for path in sorted(CLEAN_DIR.glob("page_*.txt"), key=page_number):
        page = page_number(path)
        lines = path.read_text(encoding="utf-8").splitlines()
        for value, pages in value_pages.items():
            if len(pages) == 5:
                continue
            for line in lines:
                if value in line:
                    pages.append(page)
                    examples.setdefault(value, line[:160])
                    break

        for index, line in enumerate(lines):
            for label, matches in income_matches.items():
                if len(matches) < 10 and label in line:
                    matches.append((page, lines[index : index + 4]))

    print("Part A")
    for value, pages in value_pages.items():
        if pages:
            print(f"{value} | found | pages {', '.join(map(str, pages))}")
            print(examples[value])
        else:
            print(f"{value} | not found")

    print("\nPart B")
    for label, matches in income_matches.items():
        print(label)
        for page, context in matches:
            print(f"Page {page}")
            for line in context:
                print(line[:120])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
