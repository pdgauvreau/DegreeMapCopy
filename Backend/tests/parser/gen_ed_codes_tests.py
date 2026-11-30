"""
Tests for splitting catalog gen-ed designations into requirement codes. The
strings are real values from the catalog export's designation column.
"""

import pytest

from gen_ed_codes import gen_ed_codes


@pytest.mark.parametrize("raw, codes", [
    ("HF - Humanities Exploration", ["HF"]),
    ("WR2 - Writing Requirement 2", ["WR2"]),
    ("QI - Quantitative Intensive BS", ["QI"]),
    ("DVHF - Diversity & Humanities Exploration", ["DV", "HF"]),
    ("FFHF - Fine Arts or Humanities Exploration", ["FF", "HF"]),
    ("QIIR - Methods Req: Quant Intensive & Int'l Requirement", ["QI", "IR"]),
    ("W2HF - Writing Requirement 2 or Humanities Exploration", ["WR2", "HF"]),
    ("DHBF - Diversity & (Hum or Soc/Beh Sci Exploration)", ["DV", "HF", "BF"]),
])
def test_designation_codes(raw, codes):
    assert gen_ed_codes(raw) == codes


@pytest.mark.parametrize("raw", ["", None, "-", "#VALUE!"])
def test_no_designation(raw):
    assert gen_ed_codes(raw) == []


def test_unknown_designation_is_an_error():
    with pytest.raises(ValueError, match="ZZ"):
        gen_ed_codes("ZZ - Something New")
