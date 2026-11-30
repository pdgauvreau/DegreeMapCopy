"""
Turns the catalog export's gen-ed designation text into requirement codes.

The "General Education/Baccalaureate Degree Designation" column holds one
label per course, e.g.

    "HF - Humanities Exploration"                 -> ["HF"]
    "DVHF - Diversity & Humanities Exploration"   -> ["DV", "HF"]
    "FFHF - Fine Arts or Humanities Exploration"  -> ["FF", "HF"]
    "W2HF - Writing Requirement 2 or Humanities"  -> ["WR2", "HF"]
    "DHBF - Diversity & (Hum or Soc/Beh Sci)"     -> ["DV", "HF", "BF"]

The code before " - " is a run of known tokens, so it's split greedily. "or"
pairs (FFHF) list both codes: the course can count toward either, and the
sidebar shows it under each.
"""

from __future__ import annotations

import re

# Longest tokens first so "WR2" wins over a shorter match
_TOKENS = {
    "WR1": ["WR1"], "WR2": ["WR2"], "W2": ["WR2"],
    "QL": ["QL"], "AI": ["AI"],
    "FF": ["FF"], "HF": ["HF"], "BF": ["BF"], "PS": ["PS"], "LS": ["LS"],
    "DV": ["DV"], "IR": ["IR"], "CW": ["CW"], "QI": ["QI"], "DI": ["DI"], "LR": ["LR"],
    "DH": ["DV", "HF"],
}
_TOKEN_RE = re.compile("|".join(sorted(_TOKENS, key=len, reverse=True)))


def gen_ed_codes(raw: str | None) -> list[str]:
    """Requirement codes for one catalog designation; [] for none ("-", "#VALUE!").

    Raises ValueError if the designation contains a token this module doesn't
    know, so a new catalog code is noticed rather than silently dropped.
    """
    if not raw:
        return []
    prefix = raw.split(" - ", 1)[0].strip().upper()
    if not prefix or not prefix[0].isalpha():
        return []

    codes: list[str] = []
    pos = 0
    while pos < len(prefix):
        match = _TOKEN_RE.match(prefix, pos)
        if not match:
            raise ValueError(f"Unknown gen-ed designation {raw!r}")
        for code in _TOKENS[match.group()]:
            if code not in codes:
                codes.append(code)
        pos = match.end()
    return codes
