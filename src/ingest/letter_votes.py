import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from string import ascii_letters, ascii_lowercase, ascii_uppercase

if __package__:
    from .char_report import ALLOWED, PAGE_DIR
else:
    from char_report import ALLOWED, PAGE_DIR


CANDIDATES = (*ascii_lowercase, "ff", "fi", "fl", "ffi", "ffl", "tt", "ti")
CHECK_PAGES = (131, 141, 181, 226, 229, 253)


def is_suspicious(char: str) -> bool:
    return not " " <= char <= "~" and char not in ALLOWED and char != "\x03"


def read_pages(clean_dir: Path) -> dict[int, str]:
    pages = {}
    for path in sorted(clean_dir.glob("page_*.txt")):
        page = int(path.stem.removeprefix("page_"))
        with path.open(encoding="utf-8", newline="") as stream:
            pages[page] = stream.read()
    return pages


def vote(tokens: Counter, suspicious: set[str]):
    # Use only words that were clean in the input as vocabulary evidence.
    vocabulary_counts = Counter()
    pending = {}
    for token, count in tokens.items():
        if any(char in suspicious for char in token):
            pending[token] = token
        elif len(token) >= 3:
            vocabulary_counts[token.lower()] += count
    vocabulary = {word for word, count in vocabulary_counts.items() if count >= 3}

    votes = defaultdict(Counter)
    contexts = defaultdict(Counter)
    examples = defaultdict(list)

    for _ in range(3):
        voted_chars = set()
        for raw, token in list(pending.items()):
            positions = [index for index, char in enumerate(token) if char in suspicious]
            if len(positions) != 1:
                continue

            # This occurrence cannot yield new evidence for another glyph.
            del pending[raw]
            index = positions[0]
            char = token[index]
            known_letters = "".join(letter for letter in raw if letter in ascii_letters)
            upper = raw[0] in ascii_uppercase or known_letters.isupper()
            context = "upper" if upper else "lower"
            prefix, suffix = token[:index].lower(), token[index + 1 :].lower()
            for candidate in CANDIDATES:
                word = prefix + candidate + suffix
                if word in vocabulary:
                    count = tokens[raw]
                    voted_chars.add(char)
                    votes[char][candidate] += count
                    contexts[char, candidate][context] += count
                    if len(examples[char]) < 3:
                        examples[char].append({"raw": raw, "word": word})

        replacements = {}
        for char in voted_chars:
            counts = votes[char]
            candidate, count = counts.most_common(1)[0]
            if count >= 5 and 10 * count >= 9 * counts.total():
                replacements[ord(char)] = candidate
        if not replacements:
            break
        pending = {
            raw: token.translate(replacements) for raw, token in pending.items()
        }

    return votes, contexts, examples


def analyze(pages: dict[int, str]) -> tuple[list[dict], dict[int, int]]:
    occurrences = Counter()
    page_counts = {}
    for page, text in pages.items():
        counts = Counter({
            char: count for char, count in Counter(text).items() if is_suspicious(char)
        })
        occurrences.update(counts)
        page_counts[page] = counts.total()

    token_pattern = re.compile(f"[A-Za-z{re.escape(''.join(occurrences))}]+")
    tokens = Counter()
    for text in pages.values():
        tokens.update(match.group() for match in token_pattern.finditer(text))
    votes, contexts, examples = vote(tokens, set(occurrences))

    characters = []
    for char, count in sorted(occurrences.items(), key=lambda item: (-item[1], item[0])):
        ranked = sorted(votes[char].items(), key=lambda item: (-item[1], item[0]))
        total_votes = votes[char].total()
        top, top_votes = ranked[0] if ranked else (None, 0)
        runner_up, runner_up_votes = ranked[1] if len(ranked) > 1 else (None, 0)
        candidate_contexts = {
            candidate: {
                context: contexts[char, candidate][context] for context in ("upper", "lower")
            }
            for candidate, _ in ranked
        }
        characters.append({
            "character": char,
            "code_point": f"U+{ord(char):04X}",
            "occurrences": count,
            "votes": dict(ranked),
            "top_candidate": top,
            "top_share": top_votes / total_votes if total_votes else 0.0,
            "runner_up_candidate": runner_up,
            "runner_up_share": runner_up_votes / total_votes if total_votes else 0.0,
            "context_counts": {
                context: sum(counts[context] for counts in candidate_contexts.values())
                for context in ("upper", "lower")
            },
            "candidate_context_counts": candidate_contexts,
            "examples": examples[char],
        })
    return characters, page_counts


def print_report(characters: list[dict], page_counts: dict[int, int]) -> None:
    print(f"1. Remaining suspicious characters in clean/: {sum(page_counts.values()):,} "
          f"occurrences of {len(characters)} distinct characters across "
          f"{sum(count > 0 for count in page_counts.values())} pages")

    print("\n2. Most frequent suspicious characters (upper/lower across all votes)")
    print(f"{'Code point':<10} {'Occurrences':>11} {'Top':>5} {'Votes':>7} {'Share':>7} "
          f"{'Runner-up':>9} {'Share':>7} {'Upper':>7} {'Lower':>7}")
    for entry in characters[:30]:
        top = entry["top_candidate"]
        runner_up = entry["runner_up_candidate"]
        print(f"{entry['code_point']:<10} {entry['occurrences']:>11} {top or '-':>5} "
              f"{entry['votes'].get(top, 0):>7} {entry['top_share']:>7.1%} "
              f"{runner_up or '-':>9} {entry['runner_up_share']:>7.1%} "
              f"{entry['context_counts']['upper']:>7} {entry['context_counts']['lower']:>7}")

    print("\n3. Remaining suspicious characters on selected PDF pages")
    for page in CHECK_PAGES:
        print(f"{page:>4} {page_counts.get(page, '-'):>7}")

    print("\n4. PDF pages with the most remaining suspicious characters")
    for page, count in sorted(page_counts.items(), key=lambda item: (-item[1], item[0]))[:10]:
        print(f"{page:>4} {count:>7}")


def main() -> None:
    clean_dir = PAGE_DIR / "clean"
    pages = read_pages(clean_dir)
    if not pages:
        raise SystemExit(f"No cleaned page files found in {clean_dir}")

    characters, page_counts = analyze(pages)
    report = {"suspicious_characters": characters}
    (PAGE_DIR / "letter_votes.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print_report(characters, page_counts)


if __name__ == "__main__":
    main()
