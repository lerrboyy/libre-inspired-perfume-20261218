#!/usr/bin/env python3
"""Write a short original DIY perfume recipe inspired by Libre's public notes.

Stdlib only, deterministic. Writes /output/entry.txt (UTF-8, 1-800 chars).
Local fallback: ./output/entry.txt when /output is not writable/present.
"""

import os
import stat
import sys
import tempfile

# (layer, [(ingredient, grams), ...]) — every amount a multiple of 0.1g,
# at least 0.1g, so a beginner's 0.1g scale can measure each one.
LAYERS = [
    ("Top", [
        ("mandarin oil", 0.3),
        ("lavender oil", 0.2),
        ("petitgrain oil", 0.2),
        ("blackcurrant fragrance oil", 0.1),
    ]),
    ("Heart", [
        ("orange blossom oil", 0.3),
        ("jasmine oil", 0.2),
        ("lavender oil", 0.2),
    ]),
    ("Base", [
        ("musk fragrance oil", 0.2),
        ("vanilla fragrance oil", 0.2),
        ("cedarwood oil", 0.1),
        ("ambergris accord oil", 0.1),
    ]),
]
CARRIER = ("perfumer's alcohol", 7.9)
TOTAL_G = 10.0

REQUIRED_NOTES = [
    "lavender", "mandarin", "blackcurrant", "petitgrain", "orange blossom",
    "jasmine", "musk", "vanilla", "cedar", "ambergris",
]


def build_entry() -> str:
    lines = [
        "Libre-Inspired Kitchen Perfume (original blend, not the proprietary "
        "formula) \u2014 one 10g bottle.",
        "Weigh into a small glass spray bottle on a 0.1g scale, taring "
        "between each:",
    ]
    for layer, items in LAYERS:
        parts = ", ".join(f"{name} {grams:.1f}g" for name, grams in items)
        lines.append(f"{layer}: {parts}.")
    lines.append(
        f"Add {CARRIER[0]} {CARRIER[1]:.1f}g (total {TOTAL_G:.1f}g). Cap and "
        "shake 1 minute. Macerate 2 weeks in a dark cupboard, shaking daily; "
        "rest 2 days, label/date it, then spray. Lavender-citrus sparkle "
        "melts into orange "
        "blossom and jasmine over warm vanilla musk."
    )
    lines.append(
        "Safety: patch test first \u2014 dab on inner elbow, wait 24 hours; "
        "do not use if it itches or reddens."
    )
    return "\n".join(lines) + "\n"


def validate(text: str) -> None:
    if not (1 <= len(text) <= 800):
        raise ValueError(f"entry length {len(text)} outside 1-800 chars")
    if not text.strip():
        raise ValueError("entry is only whitespace")
    text.encode("utf-8")  # raises if not UTF-8 encodable
    lowered = text.lower()
    for note in REQUIRED_NOTES:
        if note not in lowered:
            raise ValueError(f"missing note: {note}")
    amounts = [g for _, items in LAYERS for _, g in items] + [CARRIER[1]]
    for grams in amounts:
        if grams < 0.1 or abs(grams * 10 - round(grams * 10)) > 1e-9:
            raise ValueError(f"amount {grams}g not beginner-measurable")
        if f"{grams:.1f}g" not in text:
            raise ValueError(f"amount {grams:.1f}g not in text")
    if abs(sum(amounts) - TOTAL_G) > 1e-9:
        raise ValueError(f"amounts sum {sum(amounts)} != {TOTAL_G}g")
    if "patch test" not in lowered:
        raise ValueError("missing patch-test safety note")
    # Stricter checks: every ingredient appears with its own gram amount
    # (counting repeats, e.g. lavender in top and heart), layers are in
    # top -> heart -> base order, and the original-blend disclaimer plus
    # mixing/maceration steps are present.
    for _, items in LAYERS:
        for name, grams in items:
            pair = f"{name} {grams:.1f}g"
            expected = sum(
                1 for _, its in LAYERS for n, g in its
                if n == name and g == grams
            )
            if text.count(pair) != expected:
                raise ValueError(f"ingredient pair {pair!r} count mismatch")
    if f"{CARRIER[0]} {CARRIER[1]:.1f}g" not in text:
        raise ValueError("carrier amount missing")
    positions = [text.index(f"{layer}:") for layer, _ in LAYERS]
    if positions != sorted(positions):
        raise ValueError("layers out of top/heart/base order")
    for phrase in ("original blend", "not the proprietary", "shake",
                   "macerate", "24 hours"):
        if phrase not in lowered:
            raise ValueError(f"missing required phrase: {phrase}")


def output_dir() -> str:
    if os.path.isdir("/output") and os.access("/output", os.W_OK):
        return "/output"
    local = os.path.join(os.getcwd(), "output")
    os.makedirs(local, exist_ok=True)
    return local


def main() -> int:
    text = build_entry()
    validate(text)
    data = text.encode("utf-8")
    directory = output_dir()
    fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.chmod(tmp_path, 0o644)  # before rename: never ship a 0600 output
        final_path = os.path.join(directory, "entry.txt")
        os.replace(tmp_path, final_path)
    except BaseException:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise
    with open(final_path, "rb") as fh:
        read_back = fh.read()
    if read_back != data:
        raise IOError("read-back bytes differ from written bytes")
    mode = stat.S_IMODE(os.stat(final_path).st_mode)
    if mode != 0o644:
        raise IOError(f"output mode {oct(mode)} != 0o644")
    print(f"wrote {final_path}: {len(text)} chars, {len(data)} bytes, mode 0644")
    return 0


if __name__ == "__main__":
    sys.exit(main())
