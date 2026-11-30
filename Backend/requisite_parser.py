"""
DegreeMap Requisite Parser
==========================
Turns a U of U catalog prerequisite string into structured AND/OR logic.

The catalog writes prerequisites as English boolean expressions, e.g.

    Prerequisites: 'C-' or better in ((CS 1400 AND CS 1410) OR CS 1420)
    AND ('B-' or better in CS 2420) AND ('C' or better in MATH 1210)
    AND Major in Kahlert School of Computing.

The old parser pulled out every course code it could see and treated them all
as required. That is wrong in both directions: it required CS 1420 when CS 1400
+ CS 1410 would do, and it invented courses like "OR 1060" out of the connector
words themselves.

This module does it properly:

    1. NORMALIZE  - unify smart quotes, whitespace, connectors.
    2. MASK       - replace human conditions ("Instructor Consent", "AP Calc AB
                    score of 4+", "Full Major status in Computer Science") with
                    single opaque tokens BEFORE looking for boolean words. This
                    is the trick that stops the "or" inside "'C-' or better in"
                    from being read as a boolean OR.
    3. TOKENIZE   - course refs, AND, OR, parens, condition tokens. Handles
                    dept carry-over ("MATH 2250 OR 2270" -> both are MATH) and
                    glued codes ("CS1400 AND1410").
    4. PARSE      - recursive descent into an expression tree. AND binds tighter
                    than OR, which is how the catalog is written.
    5. CNF        - flatten the tree into AND-of-ORs. Each OR-clause becomes one
                    group_id in the course_prerequisites table, so this fits the
                    existing schema with no migration.

Nothing here touches the database or the CSV. It is pure text in, structure out,
which is what makes it testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

# ─────────────────────────────────────────────────────────────────────────────
# 1. NORMALIZE
# ─────────────────────────────────────────────────────────────────────────────

_SMART_QUOTES = {
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "≥": ">=", "≤": "<=", "–": "-", "—": "-",
    " ": " ",
}


# Departments whose code contains a space ("ME EN", "CH EN"). The tokenizer
# only understands single-token codes, so these are aliased to a squashed form
# during parsing and expanded again on the way out. Populate this from the CSV
# with configure_departments() before parsing.
_DEPT_ALIASES: dict[str, str] = {}
_DEPT_ALIAS_RE: re.Pattern | None = None


def configure_departments(departments) -> None:
    """Teach the parser about multi-word department codes found in the CSV."""
    global _DEPT_ALIASES, _DEPT_ALIAS_RE
    multi = sorted({d.strip().upper() for d in departments if " " in d.strip()},
                   key=len, reverse=True)
    _DEPT_ALIASES = {d.replace(" ", ""): d for d in multi}
    if multi:
        pattern = "|".join(re.escape(d).replace(r"\ ", r"\s+") for d in multi)
        _DEPT_ALIAS_RE = re.compile(rf"\b({pattern})\b(?=\s*\d{{4}})", re.IGNORECASE)
    else:
        _DEPT_ALIAS_RE = None


def expand_department(dept: str) -> str:
    """Turn an alias like MEEN back into the real code ME EN."""
    return _DEPT_ALIASES.get(dept.upper(), dept.upper())


def normalize(text: str) -> str:
    """Flatten the typographic mess the catalog ships with."""
    if not text:
        return ""
    for bad, good in _SMART_QUOTES.items():
        text = text.replace(bad, good)
    text = text.replace("&", " AND ")
    # "MATH 1210/1215/1250" is an OR list written with slashes, and
    # "DS 4140, 4350, 4530" is one written with commas.
    text = re.sub(r"(?<=\d)\s*/\s*(?=\d{4}\b)", " OR ", text)
    text = re.sub(r"(?<=\d)\s*,\s*(?=\d{4}\b)", " OR ", text)
    if _DEPT_ALIAS_RE is not None:
        text = _DEPT_ALIAS_RE.sub(lambda m: m.group(1).upper().replace(" ", ""), text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def split_prereq_coreq(text: str) -> tuple[str, str]:
    """
    Split a field that contains both sections.

    The catalog is inconsistent and sometimes misspells it ("Corerequisites:").
    Returns (prerequisite_text, corequisite_text).
    """
    if not text:
        return "", ""
    m = re.search(r"\b(?:Pre\s*[/&]\s*)?Co-?(?:re)?requisites?\s*:", text, re.IGNORECASE)
    if not m:
        return _strip_label(text), ""
    return _strip_label(text[: m.start()]), _strip_label(text[m.end():])


def _strip_label(text: str) -> str:
    return re.sub(r"^\s*Prerequisites?\s*:\s*", "", text, flags=re.IGNORECASE).strip()


# ─────────────────────────────────────────────────────────────────────────────
# 2. MASK - human conditions become opaque tokens
# ─────────────────────────────────────────────────────────────────────────────
# Order matters: longest / most specific first. Each entry is (regex, kind).
# kind "drop" means the phrase is a modifier we discard (grade floors).
# kind "cond" means it is a real requirement we keep but cannot check in code.

_MASK_RULES: list[tuple[re.Pattern, str]] = [
    # Grade floors: "'C-' or better in", '>= "B-" in', "C or higher in".
    # These qualify the course that follows; they are not separate requirements.
    (re.compile(r"""["']?[A-F][+-]?["']?\s+or\s+(?:better|higher|above)\s+in\s*""", re.I), "drop"),
    (re.compile(r""">=\s*["']?[A-F][+-]?["']?\s+in\s*""", re.I), "drop"),
    (re.compile(r"""["'][A-F][+-]?["']\s+in\s+(?=[A-Z])""", re.I), "drop"),
    (re.compile(r"""\b(?:grade\s+of\s+)?["']?[A-F][+-]?["']?\s+or\s+(?:better|higher)\b""", re.I), "drop"),

    # "Foundational Courses complete (...)" - the label precedes the real
    # expression in parentheses, so drop the label and keep the parens.
    (re.compile(r"\bFoundational\s+Courses?(?:\s+complete)?\b\s*", re.I), "drop"),

    # "NOT on (ECE or KSoC Monitoring Group)" - an academic-standing hold.
    (re.compile(r"\bNOT\s+on\s*\(?[A-Za-z][A-Za-z\s]*?Monitoring\s+Group\)?", re.I), "cond"),
    (re.compile(r"\bMonitoring\s+Group\b", re.I), "cond"),

    # AP / IB / ALEKS / ACT / SAT placement scores. Written half a dozen ways.
    # The "or higher" tail is only swallowed when a number precedes it, and
    # never when a course-ish word follows, so "OR Higher Math" stays an OR.
    (re.compile(r"\bAP\s+[A-Za-z][A-Za-z&\s:.\-]{0,34}?(?:score\s+)?of\s+\d+\+?(?:\s+or\s+(?:better|higher))?(?!\s*Math)", re.I), "cond"),
    (re.compile(r"\bAP\s+Pre-?calculus\b[A-Za-z\s]*\d*\+?", re.I), "cond"),
    (re.compile(r"\bAP\s+[A-Za-z][A-Za-z&\s\-]{0,30}?score\s+\d+\+?", re.I), "cond"),
    (re.compile(r"\bIB\s+[A-Za-z][A-Za-z&\s\-]{0,30}?(?:score\s+)?(?:of\s+)?\d+\+?", re.I), "cond"),
    (re.compile(r"\b(?:ALEKS|ACT|SAT)\b[A-Za-z\s]*?(?:score\s+)?(?:of\s+)?\d+\+?", re.I), "cond"),

    # "at least two of (A, B, C)" - an N-of-M rule. OR-groups cannot express
    # "2 of 4", so the phrase is kept as a condition and the clause is marked
    # advisory. The alternatives are still listed for the student to read.
    (re.compile(r"\bat\s+least\s+(?:\w+)\s+of\b", re.I), "cond"),
    (re.compile(r"\b\d+\s+or\s+higher\s+on\s+[A-Za-z][A-Za-z\s:.\-]*", re.I), "cond"),

    # Standing, certificates, degrees, writing requirements.
    (re.compile(r"\b(?:Graduate|PhD|Masters?|Undergraduate)\s+(?:Standing|Status)(?:\s+in\s+(?:the\s+)?(?:Department\s+of\s+)?[A-Za-z][A-Za-z\s]*)?", re.I), "cond"),
    (re.compile(r"\b[A-Za-z][A-Za-z\s]*?\b(?:Certificate|Standing)\s+Status\b", re.I), "cond"),
    (re.compile(r"\b[A-Za-z][A-Za-z\s]*?\bCertificate\b", re.I), "cond"),
    (re.compile(r"\bWR\d\s+fulfilled\b", re.I), "cond"),
    (re.compile(r"\ban\s*\(?\s*Assoc\w*\s+OR\s+Bach\w*\s+Degr\w*\.?\s*\)?", re.I), "cond"),
    (re.compile(r"\b(?:EE|CE|KSoC)(?:\s+OR\s+(?:EE|CE|KSoC))*\s+Major\b", re.I), "cond"),
    (re.compile(r"\b[A-Za-z]+\s+application\s+approved\b", re.I), "cond"),
    (re.compile(r"\bany\s+of\b", re.I), "drop"),
    (re.compile(r"\bPre-?\s*$", re.I), "drop"),

    # Major / minor / program standing. Swallow trailing "or X or Y" lists so
    # the ORs inside them never reach the boolean parser.
    (re.compile(r"\b(?:Full\s+)?Major(?:\s+or\s+Minor)?(?:\s+status)?\s+in\s+\(?[A-Za-z][A-Za-z,\s]*\)?", re.I), "cond"),
    (re.compile(r"\b(?:Full\s+)?Minor(?:\s+status)?\s+in\s+\(?[A-Za-z][A-Za-z,\s]*\)?", re.I), "cond"),
    (re.compile(r"\b[A-Z]{2,4}\s+major\b", re.I), "cond"),
    (re.compile(r"\bMember\s+of\s+[A-Za-z][A-Za-z,\s]*", re.I), "cond"),
    (re.compile(r"\bmatriculat\w+[A-Za-z,\s]*", re.I), "cond"),

    # Consent / approval.
    (re.compile(r"\bInstructor'?s?\s+Consent\b", re.I), "cond"),
    (re.compile(r"\b(?:Department|Program|Director|Advisor|Instructor)'?s?\s+(?:Consent|Approval|Permission)\b", re.I), "cond"),
    (re.compile(r"\b(?:Approved|Approval\s+of)\s+[A-Za-z][A-Za-z\s]*", re.I), "cond"),
    (re.compile(r"\bdirector\s+approval\b", re.I), "cond"),

    # Credit-count and GPA gates.
    (re.compile(r"\bat\s+least\s+\d+\s+credits?\s+in\s+[A-Za-z][A-Za-z\s]*", re.I), "cond"),
    (re.compile(r"\b\d+(?:\.\d+)?\s*GPA\b[A-Za-z\s]*", re.I), "cond"),
    (re.compile(r"\bGPA\s+of\s+\d+(?:\.\d+)?", re.I), "cond"),

    # Catch-alls seen in the CS/ECE/MATH catalog.
    (re.compile(r"\bHigher\s+Math\b", re.I), "cond"),
    (re.compile(r"\bHonors?\s+standing\b", re.I), "cond"),
    (re.compile(r"\bconcurrent\s+enrollment\b[A-Za-z\s]*", re.I), "cond"),
]


@dataclass
class _Mask:
    key: str
    text: str


def mask_conditions(text: str) -> tuple[str, list[_Mask]]:
    """
    Replace human conditions with tokens like @C0@ so the boolean tokenizer
    never sees the English words inside them.
    """
    masks: list[_Mask] = []
    for pattern, kind in _MASK_RULES:
        def _sub(m: re.Match) -> str:
            if kind == "drop":
                return " "
            key = f"@C{len(masks)}@"
            masks.append(_Mask(key, m.group(0).strip().rstrip(".,")))
            return f" {key} "
        text = pattern.sub(_sub, text)
    return re.sub(r"\s+", " ", text).strip(), masks


# ─────────────────────────────────────────────────────────────────────────────
# 3. TOKENIZE
# ─────────────────────────────────────────────────────────────────────────────

Token = tuple[str, object]  # (kind, value)

_TOKEN_RE = re.compile(
    r"""
      (?P<lparen>\()
    | (?P<rparen>\))
    | (?P<mask>@C\d+@)
    | (?P<and>\bAND\b|\band\b)
    | (?P<or>\bOR\b|\bor\b)
    | \b(?P<dept>[A-Z]{2,6})\s?(?P<cnum>\d{4})[A-Z]?\b
    | \b(?P<bnum>\d{4})[A-Z]?\b
    | (?P<word>[A-Za-z][A-Za-z'\-]*)
    | (?P<other>\S)
    """,
    re.VERBOSE,
)

# Words that are never a department, so "AND 1410" is never course AND-1410.
_NOT_DEPTS = {"AND", "OR", "IN", "OF", "THE", "A", "AN"}


def tokenize(text: str, masks: list[_Mask]) -> tuple[list[Token], list[str]]:
    """
    Produce boolean tokens. Returns (tokens, leftover_words).

    Dept carry-over: a bare 4-digit number inherits the last department seen,
    so "MATH 2250 OR 2270 OR 2271" yields three MATH courses, and
    "CS 3505 AND 3810" yields CS 3505 and CS 3810.
    """
    mask_lookup = {m.key: m.text for m in masks}
    tokens: list[Token] = []
    leftovers: list[str] = []
    last_dept: str | None = None

    for m in _TOKEN_RE.finditer(text):
        g = m.groupdict()
        if g["lparen"]:
            tokens.append(("(", None))
        elif g["rparen"]:
            tokens.append((")", None))
        elif g["and"]:
            tokens.append(("AND", None))
        elif g["or"]:
            tokens.append(("OR", None))
        elif g["mask"]:
            tokens.append(("COND", mask_lookup.get(m.group(0), "condition")))
        elif g["dept"]:
            dept, num = g["dept"].upper(), int(g["cnum"])
            if dept in _NOT_DEPTS:
                # "AND 1410" - the letters were a connector, not a department.
                if dept in ("AND", "OR"):
                    tokens.append((dept, None))
                if last_dept and 1000 <= num <= 9999:
                    tokens.append(("COURSE", (last_dept, num)))
                continue
            last_dept = dept
            tokens.append(("COURSE", (last_dept, num)))
        elif g["bnum"]:
            num = int(g["bnum"])
            if last_dept and 1000 <= num <= 9999:
                tokens.append(("COURSE", (last_dept, num)))
            else:
                leftovers.append(m.group(0))
        elif g["word"]:
            leftovers.append(m.group(0))
        # "other" (punctuation) is ignored

    return tokens, leftovers


# ─────────────────────────────────────────────────────────────────────────────
# 4. PARSE - recursive descent
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Node:
    kind: Literal["course", "cond", "and", "or"]
    course: tuple[str, int] | None = None
    text: str | None = None
    children: list["Node"] = field(default_factory=list)


class _Parser:
    def __init__(self, tokens: list[Token]):
        self.toks = tokens
        self.i = 0

    def peek(self) -> str | None:
        return self.toks[self.i][0] if self.i < len(self.toks) else None

    def next(self) -> Token:
        tok = self.toks[self.i]
        self.i += 1
        return tok

    def parse(self) -> Node | None:
        node = self.expr()
        return node

    def expr(self) -> Node | None:
        """expr := term (OR term)*"""
        left = self.term()
        if left is None:
            return None
        parts = [left]
        while self.peek() == "OR":
            self.next()
            right = self.term()
            if right is None:
                break
            parts.append(right)
        return parts[0] if len(parts) == 1 else Node("or", children=parts)

    def term(self) -> Node | None:
        """term := factor (AND factor)*"""
        left = self.factor()
        if left is None:
            return None
        parts = [left]
        while self.peek() == "AND":
            self.next()
            right = self.factor()
            if right is None:
                break
            parts.append(right)
        return parts[0] if len(parts) == 1 else Node("and", children=parts)

    def factor(self) -> Node | None:
        """factor := COURSE | COND | '(' expr ')'"""
        kind = self.peek()
        if kind is None:
            return None
        if kind == "(":
            self.next()
            inner = self.expr()
            if self.peek() == ")":
                self.next()
            return inner
        if kind == ")":
            return None
        tok_kind, value = self.next()
        if tok_kind == "COURSE":
            return Node("course", course=value)  # type: ignore[arg-type]
        if tok_kind == "COND":
            return Node("cond", text=str(value))
        # Stray AND/OR - skip and retry once.
        return self.factor()


# ─────────────────────────────────────────────────────────────────────────────
# 5. CNF - AND of ORs, which is exactly what group_id models
# ─────────────────────────────────────────────────────────────────────────────

MAX_CLAUSES = 64  # explosion guard; real catalog entries are far below this


def to_cnf(node: Node | None) -> list[list[Node]] | None:
    """
    Convert the tree to a list of clauses. Each clause is a list of leaves
    joined by OR; the clauses themselves are joined by AND.

    Returns None if the expression is too big to distribute safely.
    """
    if node is None:
        return []
    if node.kind in ("course", "cond"):
        return [[node]]
    if node.kind == "and":
        out: list[list[Node]] = []
        for child in node.children:
            part = to_cnf(child)
            if part is None:
                return None
            out.extend(part)
        return out if len(out) <= MAX_CLAUSES else None
    # OR: distribute over the children's clause sets
    child_cnfs = []
    for child in node.children:
        part = to_cnf(child)
        if part is None:
            return None
        child_cnfs.append(part)
    result: list[list[Node]] = [[]]
    for cnf in child_cnfs:
        new_result: list[list[Node]] = []
        for existing in result:
            for clause in cnf:
                new_result.append(existing + clause)
                if len(new_result) > MAX_CLAUSES:
                    return None
        result = new_result
    return result


# ─────────────────────────────────────────────────────────────────────────────
# PUBLIC RESULT
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class RequisiteGroup:
    """One OR-clause. Every member is an alternative; any one satisfies it."""
    members: list[tuple[str, int]]
    conditions: list[str]          # non-course escape hatches in this clause
    is_corequisite: bool = False

    @property
    def is_advisory(self) -> bool:
        """
        True when the clause can be satisfied by something the software cannot
        see (an AP score, instructor consent). We show it, we do not fail it.
        """
        return bool(self.conditions)


@dataclass
class RequisiteResult:
    groups: list[RequisiteGroup]
    notes: list[str]               # conditions with no course alternative
    confidence: Literal["high", "medium", "low"]
    leftovers: list[str]
    raw: str

    def to_dict(self) -> dict:
        return {
            "confidence": self.confidence,
            "notes": self.notes,
            "leftovers": self.leftovers,
            "raw": self.raw,
            "groups": [
                {
                    "members": [{"department": d, "course_number": n} for d, n in g.members],
                    "conditions": g.conditions,
                    "is_corequisite": g.is_corequisite,
                    "is_advisory": g.is_advisory,
                }
                for g in self.groups
            ],
        }


# Words that appear as leftovers but carry no requirement meaning.
_HARMLESS_LEFTOVERS = {
    "prerequisite", "prerequisites", "corequisite", "corequisites",
    "corerequisites", "and", "or", "in", "of", "the", "a", "an", "score",
    "credit", "credits", "course", "courses", "complete", "completed",
    "better", "higher", "above", "with", "for", "to", "students", "student",
    "recommended", "required", "none", "n", "may", "be", "taken",
    "pre", "co", "not", "on", "any", "all", "one", "two", "equivalent",
    "status", "standing", "group", "fulfilled", "concurrently", "same",
}


def parse_requisites(raw: str, *, as_corequisite: bool = False) -> RequisiteResult:
    """Parse one prerequisite (or corequisite) string into OR-groups."""
    raw_clean = normalize(raw)
    if not raw_clean or raw_clean in ("-", "nan", "N/A"):
        return RequisiteResult([], [], "high", [], raw)

    masked, masks = mask_conditions(raw_clean)
    tokens, leftovers = tokenize(masked, masks)
    tree = _Parser(tokens).parse()
    clauses = to_cnf(tree)

    groups: list[RequisiteGroup] = []
    notes: list[str] = []

    if clauses is None:
        # Too complex to distribute. Degrade honestly rather than guess:
        # every course becomes its own advisory group so nothing is invented.
        courses = [t[1] for t in tokens if t[0] == "COURSE"]
        conds = [str(t[1]) for t in tokens if t[0] == "COND"]
        groups = [RequisiteGroup([(expand_department(c[0]), c[1])],
                                 ["expression too complex to evaluate"], as_corequisite)
                  for c in dict.fromkeys(courses)]  # type: ignore[arg-type]
        notes = list(dict.fromkeys(conds))
        return RequisiteResult(groups, notes, "low", leftovers, raw)

    for clause in clauses:
        members = list(dict.fromkeys(
            (expand_department(n.course[0]), n.course[1])
            for n in clause if n.kind == "course"
        ))
        conds = list(dict.fromkeys(n.text for n in clause if n.kind == "cond"))
        if not members:
            notes.extend(c for c in conds if c)
            continue
        groups.append(RequisiteGroup(members, [c for c in conds if c], as_corequisite))  # type: ignore[arg-type]

    notes = list(dict.fromkeys(notes))

    meaningful = [w for w in leftovers if w.lower() not in _HARMLESS_LEFTOVERS]
    if meaningful:
        confidence = "low"
    elif notes or any(g.is_advisory for g in groups):
        confidence = "medium"
    else:
        confidence = "high"

    return RequisiteResult(groups, notes, confidence, meaningful, raw)


def describe(result: RequisiteResult) -> str:
    """One-line human summary, for the parse report and for eyeballing tests."""
    if not result.groups and not result.notes:
        return "(no requisites)"
    parts = []
    for g in result.groups:
        alts = [f"{d} {n}" for d, n in g.members] + [f"[{c}]" for c in g.conditions]
        parts.append("(" + " OR ".join(alts) + ")" if len(alts) > 1 else alts[0])
    line = " AND ".join(parts)
    if result.notes:
        line += "  + notes: " + "; ".join(result.notes)
    return line
