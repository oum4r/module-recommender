"""Module recommender.

Builds a table of links between early and later modules from past students'
marks, then scores the later modules for one student from their early marks.
Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass
from pathlib import Path

RULES = ("threshold", "own_average")


@dataclass(frozen=True)
class Module:
    code: str
    title: str
    stage: str  # "early" or "later"


@dataclass
class Table:
    rule: str
    threshold: float
    early: list[str]
    later: list[str]
    support: dict[str, dict[str, int]]
    both: dict[str, dict[str, int]]
    takers: dict[str, int]
    well: dict[str, int]
    n_students: int


def read_marks(path: str | Path) -> dict[str, dict[str, float]]:
    """Read a marks CSV. Blank cells are left out (module not taken)."""
    marks: dict[str, dict[str, float]] = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            label = row.pop("student")
            marks[label] = {
                code: float(value)
                for code, value in row.items()
                if value is not None and value.strip() != ""
            }
    return marks


def read_modules(path: str | Path) -> list[Module]:
    """Read a modules CSV with columns code,title,stage."""
    with open(path, newline="", encoding="utf-8") as fh:
        return [
            Module(r["code"].strip(), r["title"].strip(), r["stage"].strip())
            for r in csv.DictReader(fh)
        ]


def _mean(values) -> float:
    values = list(values)
    return sum(values) / len(values)


def did_well(stage_marks: dict[str, float], rule: str, threshold: float) -> dict[str, bool]:
    """Say which modules a student did well in, for the chosen rule."""
    if rule == "threshold":
        return {c: m >= threshold for c, m in stage_marks.items()}
    if rule == "own_average":
        if not stage_marks:
            return {}
        avg = _mean(stage_marks.values())
        return {c: m > avg for c, m in stage_marks.items()}
    raise ValueError(f"unknown rule: {rule}")


def weights(early_marks: dict[str, float], rule: str, threshold: float) -> dict[str, float]:
    """Weight of each early module that counts as a strength for this student."""
    if rule == "threshold":
        return {c: m for c, m in early_marks.items() if m >= threshold}
    if rule == "own_average":
        if not early_marks:
            return {}
        avg = _mean(early_marks.values())
        return {c: m - avg for c, m in early_marks.items() if m > avg}
    raise ValueError(f"unknown rule: {rule}")


def build_table(
    marks: dict[str, dict[str, float]],
    modules: list[Module],
    rule: str = "threshold",
    threshold: float = 70.0,
) -> Table:
    """Count, over past students, how often doing well in early module X goes with doing well in later module Y."""
    early = [m.code for m in modules if m.stage == "early"]
    later = [m.code for m in modules if m.stage == "later"]
    support = {x: {y: 0 for y in later} for x in early}
    both = {x: {y: 0 for y in later} for x in early}
    takers = {y: 0 for y in later}
    well = {y: 0 for y in later}
    for row in marks.values():
        early_dw = did_well({c: row[c] for c in early if c in row}, rule, threshold)
        later_dw = did_well({c: row[c] for c in later if c in row}, rule, threshold)
        for y, ok in later_dw.items():
            takers[y] += 1
            well[y] += ok
        for x, x_ok in early_dw.items():
            if not x_ok:
                continue
            for y, y_ok in later_dw.items():
                support[x][y] += 1
                both[x][y] += y_ok
    return Table(rule, threshold, early, later, support, both, takers, well, len(marks))


def link(table: Table, x: str, y: str) -> float | None:
    """P(Y | X): of students who did well in X and took Y, the share who did well in Y."""
    s = table.support[x][y]
    return table.both[x][y] / s if s > 0 else None


def general(table: Table, y: str, min_support: int) -> float | None:
    """Share of all takers of Y who did well; None when too few took it."""
    t = table.takers[y]
    if t < max(1, min_support):
        return None
    return table.well[y] / t


def score(table: Table, w: dict[str, float], min_support: int = 5) -> dict[str, float | None]:
    """Weighted average of links, per later module; None when no usable link."""
    need = max(1, min_support)
    out: dict[str, float | None] = {}
    for y in table.later:
        num = den = 0.0
        for x, wt in w.items():
            if x in table.support and table.support[x][y] >= need:
                num += wt * (table.both[x][y] / table.support[x][y])
                den += wt
        out[y] = num / den if den > 0 else None
    return out


def export_table(table: Table, modules: list[Module], min_support: int = 5) -> dict:
    """JSON-ready table: rates only, no counts, no student labels."""
    need = max(1, min_support)
    titles = {m.code: m.title for m in modules}
    links: dict[str, dict[str, float]] = {}
    for x in table.early:
        links[x] = {
            y: round(table.both[x][y] / table.support[x][y], 2)
            for y in table.later
            if table.support[x][y] >= need
        }
    thr = table.threshold
    gen = {y: general(table, y, min_support) for y in table.later}
    return {
        "rule": table.rule,
        "threshold": int(thr) if float(thr).is_integer() else thr,
        "min_support": min_support,
        "early": [{"code": x, "title": titles[x]} for x in table.early],
        "later": [
            {"code": y, "title": titles[y], "general": None if gen[y] is None else round(gen[y], 2)}
            for y in table.later
        ],
        "links": links,
    }


def export_js(
    marks: dict[str, dict[str, float]],
    modules: list[Module],
    min_support: int = 5,
    threshold: float = 70.0,
) -> str:
    """Text of table.js holding both rules."""
    data = {
        rule: export_table(build_table(marks, modules, rule, threshold), modules, min_support)
        for rule in RULES
    }
    return "window.MODULE_TABLES = " + json.dumps(data, separators=(",", ":"), ensure_ascii=False) + ";\n"


def parse_student(text: str, early: list[str]) -> dict[str, float]:
    """Parse 'M101=72,M102=55' into early marks."""
    out: dict[str, float] = {}
    for part in text.split(","):
        if not part.strip():
            continue
        code, _, value = part.partition("=")
        code = code.strip()
        if code not in early:
            raise ValueError(f"{code!r} is not an early module")
        out[code] = float(value)
    return out


def _pct(v: float | None) -> str:
    return "n/a" if v is None else f"{round(v * 100)}%"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Module recommender")
    p.add_argument("--marks", required=True)
    p.add_argument("--modules", required=True)
    p.add_argument("--rule", choices=RULES, default="threshold")
    p.add_argument("--threshold", type=float, default=70.0)
    p.add_argument("--min-support", type=int, default=5)
    p.add_argument("--student", help='early marks, for example "M101=72,M102=55"')
    p.add_argument("--export", metavar="DIR", help="write DIR/table.js (both rules)")
    args = p.parse_args(argv)

    marks = read_marks(args.marks)
    modules = read_modules(args.modules)
    titles = {m.code: m.title for m in modules}
    table = build_table(marks, modules, args.rule, args.threshold)

    if args.export:
        out_dir = Path(args.export)
        out_dir.mkdir(parents=True, exist_ok=True)
        with open(out_dir / "table.js", "w", encoding="utf-8", newline="\n") as fh:
            fh.write(export_js(marks, modules, args.min_support, args.threshold))
        print(f"Wrote {out_dir / 'table.js'}")

    gen = {y: general(table, y, args.min_support) for y in table.later}
    if args.student is None:
        print(f"Rule: {args.rule}. Past students: {table.n_students}.")
        print("General list (share of takers who did well):")
        for y in sorted(table.later, key=lambda c: (gen[c] is None, -(gen[c] or 0), c)):
            print(f"  {y:<6} {titles[y]:<24} {_pct(gen[y])}")
        total = len(table.early) * len(table.later)
        kept = len(export_table(table, modules, args.min_support)["links"]) and sum(
            len(v) for v in export_table(table, modules, args.min_support)["links"].values()
        )
        print(f"Links kept: {kept}. Links left out: {total - kept} (fewer than {args.min_support} past students).")
        return 0

    try:
        early_marks = parse_student(args.student, table.early)
    except ValueError as err:
        p.error(str(err))
    w = weights(early_marks, args.rule, args.threshold)
    sc = score(table, w, args.min_support)
    print(f"Rule: {args.rule}. Early modules counted as strengths: {', '.join(w) or 'none'}.")
    print(f"  {'Module':<6} {'Title':<24} {'Personal':>8} {'General':>8}")
    order = sorted(table.later, key=lambda c: (sc[c] is None, -(sc[c] or 0), c))
    for y in order:
        print(f"  {y:<6} {titles[y]:<24} {_pct(sc[y]):>8} {_pct(gen[y]):>8}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
