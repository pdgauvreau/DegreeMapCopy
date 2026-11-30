"""
DegreeMap Course Catalog Parser (v2)
====================================
Reads the U of U courses report CSV and writes structured JSON for the seeder.

What changed from v1 and why
----------------------------
v1 pulled every course code out of the prerequisite text and treated them all as
required. Three things went wrong:

  * "MATH 1050 OR 1060 OR 1080" created fake courses called "OR 1060" and
    "OR 1080", because the regex read the word OR as a department code.
  * "(CS 1400 AND CS 1410) OR CS 1420" became "all three required", which is
    strictly wrong -- CS 1420 alone is enough.
  * 1158 of 1217 rows were stamped "low confidence" and then imported anyway.

v2 parses the prerequisite text as an actual boolean expression (see
requisite_parser.py) and emits OR-groups. Each group maps to one `group_id` in
the course_prerequisites table, which the schema already supports.

Outputs (to ../output/)
-----------------------
  courses.json        one row per course
  prerequisites.json  one row per (course, group, member) -- ready to seed
  requisite_notes.json  human conditions we cannot check in code, for display
  parse_report.txt    what parsed cleanly and what a human still needs to read

Usage
-----
    uv run python parse_catalog.py [--core-only] [--csv PATH]
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from requisite_parser import (  # noqa: E402
    RequisiteResult,
    configure_departments,
    describe,
    expand_department,
    parse_requisites,
    split_prereq_coreq,
)

# ── CONFIG ────────────────────────────────────────────────────────────────────
DEFAULT_CSV = Path(__file__).parent / "courses-report.csv"
OUTPUT_DIR = Path(__file__).parent.parent / "output"

# Departments the MVP plans against. Any department referenced by one of their
# prerequisites is pulled in automatically so no edge is silently dropped.
CORE_DEPARTMENTS = {"CS", "DS", "ECE", "MATH"}

# Exact column names in the registrar export. If the export changes, fix here.
COL_DEPT = "Subject code"
COL_NUMBER = "Catalog Number"
COL_CREDITS_MIN = "Credits - Semester  Credit Hours - Minimum Credits"
COL_CREDITS_MAX = "Credits - Semester  Credit Hours - Maximum Credits"
COL_REQUIRED = "Required Requisite(s): "
COL_RECOMMENDED = "Recommended background knowledge:"
COL_GENED = "General  Education/Baccalaureate Degree Designation"
COL_TERMS = "Semesters Typically Offered"
COL_CROSSLIST = "Cross Listed Courses"

EMPTY = {"-", "", "nan", "N/A", "None"}

# "ECE3530 Eng Prob Stats" -> ("ECE", 3530, "Eng Prob Stats")
CROSSLIST_RE = re.compile(r"\b([A-Z]{2,6})\s?(\d{4})[A-Z]?\b\s*(.*)")


def clean(value: str | None) -> str:
    if value is None:
        return ""
    value = value.strip()
    return "" if value in EMPTY else value


def to_float(value: str, fallback: float = 0.0) -> float:
    try:
        return float(clean(value))
    except (TypeError, ValueError):
        return fallback


def parse_crosslist(raw: str) -> list[tuple[str, int, str]]:
    """Pull (dept, number, title) out of the Cross Listed Courses column."""
    out = []
    for chunk in re.split(r"[;,]", raw):
        chunk = chunk.strip()
        if not chunk:
            continue
        m = CROSSLIST_RE.match(chunk)
        if m:
            out.append((m.group(1).upper(), int(m.group(2)), m.group(3).strip()))
    return out


# ── LOAD ──────────────────────────────────────────────────────────────────────

def read_rows(csv_path: Path) -> list[dict]:
    with open(csv_path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [c for c in (COL_DEPT, COL_NUMBER, COL_REQUIRED) if c not in (reader.fieldnames or [])]
        if missing:
            print("ERROR: the CSV is missing expected columns:")
            for c in missing:
                print(f"  {c!r}")
            print("\nColumns actually present:")
            for c in reader.fieldnames or []:
                print(f"  {c!r}")
            sys.exit(1)
        return list(reader)


# ── MAIN ──────────────────────────────────────────────────────────────────────

def main() -> None:
    ap = argparse.ArgumentParser(description="Parse the U of U catalog CSV into DegreeMap JSON.")
    ap.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    ap.add_argument("--core-only", action="store_true",
                    help="Only parse CS/DS/ECE/MATH plus whatever they reference. "
                         "The default is every department in the file, because a "
                         "student plans gen-eds too.")
    args = ap.parse_args()

    if not args.csv.exists():
        print(f"ERROR: {args.csv} not found. Put the registrar export there or pass --csv.")
        sys.exit(1)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    rows = read_rows(args.csv)
    print(f"Read {len(rows)} rows from {args.csv.name}")

    # Multi-word codes like "ME EN" must be known before any text is parsed.
    configure_departments({clean(r.get(COL_DEPT)) for r in rows})

    # ---- Pass 1: index every course in the file, so prereq targets resolve ----
    catalog: dict[tuple[str, int], dict] = {}
    titles: dict[tuple[str, int], str] = {}

    for row in rows:
        dept = clean(row.get(COL_DEPT)).upper()
        num_raw = clean(row.get(COL_NUMBER))
        digits = re.sub(r"[^0-9]", "", num_raw)
        if not dept or not digits:
            continue
        number = int(digits)
        if not (1000 <= number <= 9999):
            continue

        key = (dept, number)
        credits_min = to_float(row.get(COL_CREDITS_MIN, ""), 0.0)
        credits_max = to_float(row.get(COL_CREDITS_MAX, ""), credits_min)
        crosslist = parse_crosslist(clean(row.get(COL_CROSSLIST, "")))

        # The cross-list column is the only place this export carries a title.
        for x_dept, x_num, x_title in crosslist:
            if x_title:
                titles.setdefault((x_dept, x_num), x_title)
                titles.setdefault(key, x_title)

        catalog[key] = {
            "department": dept,
            "course_number": number,
            "credits": credits_min,
            "credits_max": credits_max,
            "terms_offered": clean(row.get(COL_TERMS, "")),
            "gen_ed": clean(row.get(COL_GENED, "")),
            "cross_listed": [{"department": d, "course_number": n} for d, n, _ in crosslist],
            "raw_required": clean(row.get(COL_REQUIRED, "")),
            "raw_recommended": clean(row.get(COL_RECOMMENDED, "")),
        }

    print(f"Indexed {len(catalog)} distinct courses across {len({k[0] for k in catalog})} departments")

    # ---- Pass 2: parse requisites for the departments we care about ----------
    if args.core_only:
        target_keys = {k for k in catalog if k[0] in CORE_DEPARTMENTS}
    else:
        target_keys = set(catalog)

    parsed: dict[tuple[str, int], tuple[RequisiteResult, RequisiteResult]] = {}
    referenced: set[tuple[str, int]] = set()

    for key in sorted(target_keys):
        raw = catalog[key]["raw_required"]
        pre_text, co_text = split_prereq_coreq(raw)
        pre = parse_requisites(pre_text)
        co = parse_requisites(co_text, as_corequisite=True) if co_text else parse_requisites("")
        parsed[key] = (pre, co)
        for result in (pre, co):
            for group in result.groups:
                group.members = [(expand_department(d), n) for d, n in group.members]
                referenced.update(group.members)

    # Pull in any department a prerequisite points at, so no edge is dropped.
    include = set(target_keys)
    if args.core_only:
        extra_depts = {d for d, _ in referenced} - CORE_DEPARTMENTS
        include |= {k for k in catalog if k[0] in extra_depts}
        print(f"Pulled in {len(extra_depts)} extra departments referenced by prerequisites: "
              f"{', '.join(sorted(extra_depts))}")

    # ---- Write courses.json --------------------------------------------------
    courses_out = []
    for key in sorted(include):
        row = catalog[key]
        dept, number = key
        courses_out.append({
            "department": dept,
            "course_number": number,
            "name": titles.get(key, f"{dept} {number}"),
            "has_real_name": key in titles,
            "credits": row["credits"],
            "credits_max": row["credits_max"],
            "description": "",  # this export carries no description column
            "terms_offered": row["terms_offered"],
            "gen_ed": row["gen_ed"],
            "cross_listed": row["cross_listed"],
        })

    (OUTPUT_DIR / "courses.json").write_text(
        json.dumps(courses_out, indent=2), encoding="utf-8"
    )

    # ---- Write prerequisites.json -------------------------------------------
    # One row per (course, group, member). group_index becomes group_id in the DB.
    prereq_rows: list[dict] = []
    notes_rows: list[dict] = []
    dropped_missing: list[str] = []

    for key in sorted(target_keys):
        dept, number = key
        pre, co = parsed[key]
        group_index = 0

        for result in (pre, co):
            for group in result.groups:
                members = []
                for m_dept, m_num in group.members:
                    if (m_dept, m_num) not in catalog:
                        dropped_missing.append(f"{dept} {number} -> {m_dept} {m_num}")
                        continue
                    if (m_dept, m_num) == key:
                        continue  # a course is never its own prerequisite
                    members.append((m_dept, m_num))
                if not members:
                    continue
                for m_dept, m_num in members:
                    prereq_rows.append({
                        "course_dept": dept,
                        "course_number": number,
                        "requisite_dept": m_dept,
                        "requisite_number": m_num,
                        "group_index": group_index,
                        "group_size": len(members),
                        "is_corequisite": group.is_corequisite,
                        "is_advisory": group.is_advisory,
                        "conditions": group.conditions,
                        "confidence": result.confidence,
                        "raw_text": result.raw[:400],
                    })
                group_index += 1

            for note in result.notes:
                notes_rows.append({
                    "course_dept": dept,
                    "course_number": number,
                    "note": note,
                    "kind": "corequisite" if result is co else "prerequisite",
                })

    (OUTPUT_DIR / "prerequisites.json").write_text(
        json.dumps(prereq_rows, indent=2), encoding="utf-8"
    )
    (OUTPUT_DIR / "requisite_notes.json").write_text(
        json.dumps(notes_rows, indent=2), encoding="utf-8"
    )

    # ---- Report --------------------------------------------------------------
    conf = Counter(parsed[k][0].confidence for k in target_keys if catalog[k]["raw_required"])
    needs_review = [
        (k, parsed[k][0]) for k in sorted(target_keys)
        if parsed[k][0].confidence == "low" and catalog[k]["raw_required"]
    ]
    with_reqs = [k for k in target_keys if catalog[k]["raw_required"]]
    groups_total = len({(r["course_dept"], r["course_number"], r["group_index"]) for r in prereq_rows})
    or_groups = len({(r["course_dept"], r["course_number"], r["group_index"])
                     for r in prereq_rows if r["group_size"] > 1})
    named = sum(1 for c in courses_out if c["has_real_name"])

    lines = [
        "DegreeMap Catalog Parse Report (v2)",
        "=" * 60,
        f"Source file:            {args.csv.name}",
        f"Departments parsed:     {', '.join(sorted(CORE_DEPARTMENTS)) if args.core_only else 'ALL'}",
        "",
        "COURSES",
        "-" * 40,
        f"  Courses written:            {len(courses_out)}",
        f"  With a real title:          {named}   ({named * 100 // max(len(courses_out), 1)}%)",
        f"  Title falls back to code:   {len(courses_out) - named}",
        "  NOTE: this export has no course-title column. Titles above were",
        "  recovered from the Cross Listed Courses field only. A second data",
        "  source is required to name the rest.",
        "",
        "PREREQUISITES",
        "-" * 40,
        f"  Courses with requisite text: {len(with_reqs)}",
        f"  Requirement groups built:    {groups_total}",
        f"    of which are OR-groups:    {or_groups}",
        f"  Individual member rows:      {len(prereq_rows)}",
        f"  Corequisite rows:            {sum(1 for r in prereq_rows if r['is_corequisite'])}",
        f"  Advisory rows (has a human escape hatch): {sum(1 for r in prereq_rows if r['is_advisory'])}",
        f"  Unenforceable notes captured: {len(notes_rows)}",
        f"  Edges dropped (target not in catalog): {len(dropped_missing)}",
        "",
        "PARSE CONFIDENCE",
        "-" * 40,
        f"  high   {conf.get('high', 0):>5}   fully understood, safe to import",
        f"  medium {conf.get('medium', 0):>5}   understood, plus a human condition we display but cannot check",
        f"  low    {conf.get('low', 0):>5}   a human should read these",
        "",
        "SAMPLE: KEY CS CHAINS",
        "-" * 40,
    ]

    for dept, num in [("CS", 1400), ("CS", 1410), ("CS", 2420), ("CS", 3500),
                      ("CS", 3505), ("CS", 4150), ("CS", 4400), ("CS", 4530)]:
        key = (dept, num)
        if key in parsed:
            pre, co = parsed[key]
            lines.append(f"  {dept} {num}")
            lines.append(f"    prereq: {describe(pre)}")
            if co.groups or co.notes:
                lines.append(f"    coreq:  {describe(co)}")
        else:
            lines.append(f"  {dept} {num}: not in catalog")

    if needs_review:
        lines += ["", "NEEDS A HUMAN READ", "-" * 40]
        for key, result in needs_review[:60]:
            lines.append(f"  {key[0]} {key[1]}")
            lines.append(f"    raw:    {result.raw[:160]}")
            lines.append(f"    parsed: {describe(result)}")
            lines.append(f"    didn't understand: {', '.join(result.leftovers[:12])}")
            lines.append("")
        if len(needs_review) > 60:
            lines.append(f"  ... and {len(needs_review) - 60} more.")

    if dropped_missing:
        lines += ["", "DROPPED EDGES (prereq target absent from this export)", "-" * 40]
        for item in sorted(set(dropped_missing))[:40]:
            lines.append(f"  {item}")

    (OUTPUT_DIR / "parse_report.txt").write_text("\n".join(lines), encoding="utf-8")

    print()
    print("=" * 60)
    print(f"Courses:            {len(courses_out)} ({named} with real titles)")
    print(f"Requirement groups: {groups_total} ({or_groups} are OR-groups)")
    print(f"Member rows:        {len(prereq_rows)}")
    print(f"Confidence:         high {conf.get('high', 0)} / medium {conf.get('medium', 0)} / low {conf.get('low', 0)}")
    print(f"Wrote {OUTPUT_DIR}/courses.json, prerequisites.json, requisite_notes.json, parse_report.txt")


if __name__ == "__main__":
    main()
