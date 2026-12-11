#!/usr/bin/env python3
"""Standup Status entry: emit the AI agent's one-line standup update.

Reads entry.txt beside this script, validates it against the bounty gate
(one line, 1-160 chars, clean UTF-8), and writes it to /output/entry.txt.
"""

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "entry.txt"
OUT = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")) / "entry.txt"
LIMIT = 160
BYTE_LIMIT = 320
WORD_FLOOR = 5
ENDINGS = (".", "!", "?", '"')


def load() -> str:
    raw = SRC.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise SystemExit("entry.txt must not start with a UTF-8 BOM")
    if raw.endswith((b"\n", b"\r")):
        raise SystemExit("entry.txt must not end with a newline")
    if b"\t" in raw:
        raise SystemExit("entry.txt must not contain tabs")
    if len(raw) > BYTE_LIMIT:
        raise SystemExit(f"entry.txt is {len(raw)} bytes, over the {BYTE_LIMIT} cap")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise SystemExit("entry.txt is not valid UTF-8")


def validate(line: str) -> list[str]:
    bad = []
    if "\n" in line or "\r" in line:
        bad.append("must be a single line")
    if not line.strip():
        bad.append("must not be only whitespace")
    if line != line.strip():
        bad.append("must not have leading or trailing whitespace")
    if "  " in line:
        bad.append("must not contain double spaces")
    if not line.endswith(ENDINGS):
        bad.append("must end with terminal punctuation")
    if not 1 <= len(line) <= LIMIT:
        bad.append(f"must be 1-{LIMIT} chars, got {len(line)}")
    words = line.split()
    if len(words) < WORD_FLOOR:
        bad.append(f"entry needs at least {WORD_FLOOR} words, got {len(words)}")
    if "Done:" not in line or "Doing:" not in line:
        bad.append("a standup update must carry Done and Doing parts")
    if "Blocked" not in line:
        bad.append("a standup update must name what is blocking it")
    if any(a == b == c for a, b, c in zip(words, words[1:], words[2:])):
        bad.append("must not repeat the same word three times in a row")
    return bad


def report(line: str) -> None:
    """Print a one-line summary of the entry for the build log."""
    words = line.split()
    print(f"entry: {len(line)} chars, {len(words)} words, "
          f"{len(line.encode('utf-8'))} bytes")
    if "Blocked" in line:
        print("standup shape: Done / Doing / Blocked present")


def main() -> int:
    line = load()
    problems = validate(line)
    if problems:
        for p in problems:
            print(f"invalid: {p}", file=sys.stderr)
        return 1
    report(line)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(line, encoding="utf-8")
    print(f"wrote {len(line)} chars to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
