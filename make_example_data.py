"""Write made-up example data to example/marks.csv and example/modules.csv.

Every mark is made up. The numbers come from a seeded random generator
(random.Random(2026)) and describe no real student.

Each mark is a student level, plus a module difficulty, plus two hidden
strengths ("theory" and "practical") that load differently on different
modules, plus noise. Marks are rounded and clipped to 0..100.
"""
from __future__ import annotations

import csv
import io
import random
from pathlib import Path

EARLY = [
    ("M101", "Circuits"), ("M102", "Programming 1"), ("M103", "Mathematics 1"),
    ("M104", "Materials"), ("M201", "Signals and Systems"), ("M202", "Programming 2"),
    ("M203", "Electronics"), ("M204", "Mathematics 2"),
]
LATER = [
    ("M301", "Control Systems"), ("M302", "Digital Design"), ("M303", "Communications"),
    ("M304", "Power Systems"), ("M305", "Embedded Systems"), ("M306", "Data Analysis"),
]
N_STUDENTS = 80


def generate() -> tuple[str, str]:
    """Return the text of marks.csv and modules.csv."""
    rng = random.Random(2026)
    codes = [c for c, _ in EARLY + LATER]
    later_codes = {c for c, _ in LATER}
    difficulty = {c: rng.uniform(-6, 6) for c in codes}
    loading = {}
    for c in codes:
        theory = rng.uniform(0, 1.3)
        loading[c] = (theory, 1.3 - theory)
    take_rate = {c: rng.uniform(0.35, 0.75) for c, _ in LATER}

    marks_buf = io.StringIO()
    writer = csv.writer(marks_buf, lineterminator="\n")
    writer.writerow(["student"] + codes)
    for i in range(1, N_STUDENTS + 1):
        level = rng.gauss(60, 8)
        theory = rng.gauss(0, 6)
        practical = rng.gauss(0, 6)
        row: list[str | int] = [f"S{i:03d}"]
        for c in codes:
            if c in later_codes and rng.random() >= take_rate[c]:
                row.append("")
                continue
            lt, lp = loading[c]
            mark = level + difficulty[c] + lt * theory + lp * practical + rng.gauss(0, 6)
            row.append(max(0, min(100, round(mark))))
        writer.writerow(row)

    mod_buf = io.StringIO()
    writer = csv.writer(mod_buf, lineterminator="\n")
    writer.writerow(["code", "title", "stage"])
    for c, t in EARLY:
        writer.writerow([c, t, "early"])
    for c, t in LATER:
        writer.writerow([c, t, "later"])
    return marks_buf.getvalue(), mod_buf.getvalue()


def main() -> None:
    out = Path(__file__).resolve().parent / "example"
    out.mkdir(exist_ok=True)
    marks_text, modules_text = generate()
    for name, text in (("marks.csv", marks_text), ("modules.csv", modules_text)):
        with open(out / name, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    print(f"Wrote {out / 'marks.csv'} and {out / 'modules.csv'}")


if __name__ == "__main__":
    main()
