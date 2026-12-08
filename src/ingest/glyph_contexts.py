import re
from collections import Counter, defaultdict
from pathlib import Path

if __package__:
    from .char_report import PAGE_DIR
else:
    from char_report import PAGE_DIR


GLYPHS = (
    "\u037B", "\u0357", "\u0374", "\u034D", "\u0398", "\u043D", "\u0169", "\uF0D8", "\u0DB8",
)
CONTROLS = ("\x04", "\x11", "\x12", "\x18")


def character_check(char: str, limit: int) -> tuple[str, re.Pattern[str], int]:
    return f"U+{ord(char):04X}", re.compile(re.escape(char)), limit


GLYPH_CHECKS = [character_check(char, 6) for char in GLYPHS]
DIAGNOSTIC_CHECKS = [
    ("(a) Slash followed by a lowercase letter", re.compile(r"(?:^|(?<=[ (\r]))/[a-z]", re.MULTILINE), 15),
    ("(b) Less-than sign followed by a lowercase letter", re.compile(r"<[a-z]"), 15),
    *(character_check(char, 5) for char in CONTROLS),
]


def format_context(text: str, match: re.Match[str]) -> str:
    context = text[max(0, match.start() - 20) : match.end() + 20]
    context = context.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\u23CE")
    return "".join(char if char.isprintable() else repr(char)[1:-1] for char in context)


def print_contexts(page_files: list[Path]) -> None:
    totals = Counter()
    page_contexts = defaultdict(list)
    for path in page_files:
        page = int(path.stem.removeprefix("page_"))
        with path.open(encoding="utf-8", newline="") as stream:
            text = stream.read()
        for label, pattern, _ in GLYPH_CHECKS + DIAGNOSTIC_CHECKS:
            matches = pattern.finditer(text)
            first = next(matches, None)
            if first is not None:
                totals[label] += 1 + sum(1 for _ in matches)
                page_contexts[label].append((page, format_context(text, first)))

    for heading, checks in (("Remaining glyphs", GLYPH_CHECKS), ("\nDiagnostics", DIAGNOSTIC_CHECKS)):
        print(heading)
        for label, _, limit in checks:
            contexts = page_contexts[label]
            print(f"{label}: {totals[label]:,} occurrences across {len(contexts)} pages")
            # Spread examples across the document while taking at most one per page.
            if len(contexts) > limit:
                contexts = [contexts[i * (len(contexts) - 1) // (limit - 1)] for i in range(limit)]
            for page, context in contexts:
                print(f"  PDF page {page}: {context}"[:120])


def main() -> None:
    clean_dir = PAGE_DIR / "clean"
    page_files = sorted(clean_dir.glob("page_*.txt"))
    if not page_files:
        raise SystemExit(f"No cleaned page files found in {clean_dir}")
    print_contexts(page_files)


if __name__ == "__main__":
    main()
