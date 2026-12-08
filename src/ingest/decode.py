import re
from collections import Counter
from pathlib import Path
from string import ascii_letters

if __package__:
    from .char_report import ALLOWED, PAGE_DIR
else:
    from char_report import ALLOWED, PAGE_DIR


MAPPING = {
    "\u03EC": "0",
    "\u03ED": "1",
    "\u03EE": "2",
    "\u03EF": "3",
    "\u03F0": "4",
    "\u03F1": "5",
    "\u03F2": "6",
    "\u03F3": "7",
    "\u03F4": "8",
    "\u03F5": "9",
    "\u0F24": "\u20B9",
    "\u0439": "%",
    "\u0358": ".",
    "\u035E": '"',
    "\u035F": '"',
    "\u037E": "(",
    "\u037F": ")",
    "\u0372": "-",
    "\uFB00": "ff",
    "\uFB01": "fi",
    "\uFB02": "fl",
    "\uFB03": "ffi",
    "\uFB04": "ffl",
}
LETTER_MAP = {
    "\u012E": "fi",
    "\u01C0": "v",
    "\u01C6": "x",
    "\u01C1": "w",
    "\u01A9": "tt",
    "\u0138": "ffi",
    "\u016C": "k",
    "\u0150": "g",
}
TRANSLATION = str.maketrans(MAPPING | LETTER_MAP)
FIGURES = ("2,55,324", "2,14,853", "2,59,286", "2,24,495")
TOKEN_SEPARATORS = "".join(chr(code) for code in range(32, 127) if chr(code) not in ascii_letters)
TOKEN_PATTERN = re.compile(rf"[^\s\x03{re.escape(TOKEN_SEPARATORS + ''.join(sorted(ALLOWED)))}]+")


def print_letter_examples(examples: dict[str, dict[int, str]]) -> None:
    print("\nWhole-token letter replacements, raw -> decoded:")
    by_glyph = sorted(examples.values(), key=len)
    used_pages = set()
    for _ in range(12):
        previous_count = len(used_pages)
        for page_examples in by_glyph:
            unused = ((page, token) for page, token in page_examples.items() if page not in used_pages)
            example = next(unused, None)
            if example is None:
                continue
            page, token = example
            decoded = token.translate(TRANSLATION)
            raw_label = "".join(char if char.isprintable() else repr(char)[1:-1] for char in token)
            decoded_label = "".join(char if char.isprintable() else repr(char)[1:-1] for char in decoded)
            print(f"  PDF page {page}: {raw_label} -> {decoded_label}")
            used_pages.add(page)
            if len(used_pages) == 12:
                return
        if len(used_pages) == previous_count:
            return


def main() -> None:
    page_files = sorted(PAGE_DIR.glob("page_*.txt"))
    if not page_files:
        raise SystemExit(f"No extracted page files found in {PAGE_DIR}")

    clean_dir = PAGE_DIR / "clean"
    clean_dir.mkdir(exist_ok=True)
    replacements = Counter()
    letter_replacements = Counter()
    letter_examples: dict[str, dict[int, str]] = {char: {} for char in LETTER_MAP}
    suspicious_totals = Counter()
    pages_affected = Counter()
    suspicious_page_count = 0
    matching_pages: dict[str, list[int]] = {figure: [] for figure in FIGURES}
    matching_lines: dict[str, str] = {}

    for page_file in page_files:
        page_number = int(page_file.stem.removeprefix("page_"))
        with page_file.open(encoding="utf-8", newline="") as stream:
            raw_text = stream.read()
        replacements.update(char for char in raw_text if char in MAPPING)
        page_letter_counts = Counter(char for char in raw_text if char in LETTER_MAP)
        letter_replacements.update(page_letter_counts)
        if page_letter_counts:
            for match in TOKEN_PATTERN.finditer(raw_text):
                token = match.group()
                for char in LETTER_MAP.keys() & set(token):
                    letter_examples[char].setdefault(page_number, token)
        decoded_text = raw_text.translate(TRANSLATION)
        clean_file = clean_dir / f"page_{page_number:04d}.txt"
        clean_file.write_text(decoded_text, encoding="utf-8", newline="")

        suspicious = Counter(
            char for char in decoded_text if not " " <= char <= "~" and char not in ALLOWED
        )
        suspicious_totals.update(suspicious)
        pages_affected.update(suspicious.keys())
        suspicious_page_count += bool(suspicious)

        for figure, pages in matching_pages.items():
            if figure in decoded_text and len(pages) < 5:
                pages.append(page_number)
                if figure not in matching_lines:
                    line = next(line for line in decoded_text.splitlines() if figure in line)
                    start = max(0, line.index(figure) + len(figure) - 160)
                    matching_lines[figure] = line[start : start + 160]

    category_totals = Counter()
    for char, count in replacements.items():
        value = MAPPING[char]
        if value.isdigit():
            category_totals["Digits"] += count
        elif len(value) > 1:
            category_totals["Ligatures"] += count
        else:
            category_totals["Symbols"] += count

    print(f"Pages processed: {len(page_files)}")
    print("Replacements by category:")
    for category in ("Digits", "Symbols", "Ligatures"):
        print(f"  {category}: {category_totals[category]}")

    print("\nReplacements by letter mapping:")
    for char, replacement in LETTER_MAP.items():
        print(f"  U+{ord(char):04X} -> {replacement}: {letter_replacements[char]:,}")
    print(f"Remaining suspicious occurrences: {suspicious_totals.total():,} "
          f"across {suspicious_page_count} pages")
    print_letter_examples(letter_examples)

    print("\nMost frequent remaining suspicious characters:")
    print(f"{'Char':<12} {'Code point (decimal)':>20} {'Count':>7} {'Pages affected':>14}")
    for char, count in sorted(suspicious_totals.items(), key=lambda item: (-item[1], item[0]))[:15]:
        label = char if char.isprintable() else ascii(char)[1:-1]
        print(f"{label:<12} {ord(char):>20} {count:>7} {pages_affected[char]:>14}")

    print("\nValidation results:")
    for figure, pages in matching_pages.items():
        if pages:
            page_list = ", ".join(map(str, pages))
            print(f"{figure}: found | PDF pages: {page_list} | {matching_lines[figure]}")
        else:
            print(f"{figure}: not found | PDF pages: none | matching line: none")


if __name__ == "__main__":
    main()
