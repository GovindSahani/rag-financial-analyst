import sys
from collections import Counter, defaultdict
from pathlib import Path

import pymupdf

if __package__:
    from .char_report import ALLOWED, PAGE_DIR
else:
    from char_report import ALLOWED, PAGE_DIR


PDF_PATH = Path("data/raw/tcs_fy25.pdf")
REPORT_PATH = PAGE_DIR / "glyph_evidence.txt"
ALLOWED_GLYPHS = ALLOWED | frozenset("ﬁﬀ")
LABELS = ("Revenue from operations", "Total income")


def is_suspicious(char: str) -> bool:
    return not " " <= char <= "~" and char not in ALLOWED_GLYPHS


def collect_evidence(pages) -> list[str]:
    counts = Counter()
    fonts = defaultdict(set)
    contexts = defaultdict(list)
    matches = {label: [] for label in LABELS}

    for page in pages:
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                spans = line["spans"]
                for span in spans:
                    text = span["text"]
                    for index, char in enumerate(text):
                        if not is_suspicious(char):
                            continue
                        counts[char] += 1
                        fonts[char].add(span["font"])
                        if len(contexts[char]) < 2:
                            context = text[max(0, index - 8) : index + 9]
                            contexts[char].append(context.replace("\n", "").replace("\r", ""))

                raw_line = "".join(span["text"] for span in spans)
                for label, examples in matches.items():
                    if len(examples) == 8:
                        continue
                    _, found, suffix = raw_line.partition(label)
                    if found and sum(char.isdigit() or is_suspicious(char) for char in suffix) >= 3:
                        examples.append(f"Page {page.number + 1}: {raw_line}")

    report = ["Part 1 - 30 most frequent suspicious characters"]
    report.append("Char | Code point (decimal) | Count | Fonts | Example contexts")
    for char, count in counts.most_common(30):
        font_names = ", ".join(sorted(fonts[char]))
        examples = " | ".join(repr(context) for context in contexts[char])
        report.append(f"{char!r} | {ord(char)} | {count} | {{{font_names}}} | {examples}")

    for part, (label, examples) in enumerate(matches.items(), start=2):
        report.extend(("", f"Part {part} - {label}"))
        report.extend(examples or ["No matching lines found."])

    return report


def main() -> None:
    with pymupdf.open(PDF_PATH) as document:
        report = collect_evidence(document)

    REPORT_PATH.write_text("\n".join(report) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in report:
        print(line[:200])


if __name__ == "__main__":
    main()
