"""PreviousFuel / ConversionYear / Conversion [ref], both pipeline tabs (added 2026-12-27)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from check_shard_coverage import conversion_problems  # noqa: E402
from ref_pairs import discover_ref_pairs  # noqa: E402


@pytest.mark.parametrize("fuel,year", [("", ""), (None, None), ("oil", "2013"), ("oil", ""), ("gas", 2017),
                                       ("oil; NGL", "2013; 2018"), ("NGL; oil; NGL", "unknown; 2024; 2026")])
def test_accepted(fuel, year):
    assert conversion_problems(fuel, year) == []


@pytest.mark.parametrize("fuel,year", [("", "2013"), ("crude", "2013"), ("oil", "unknown"), ("oil", "2013; 2018"),
                                       ("oil; NGL", "2013"), ("oil; NGL", ""), ("oil", "Jan 2013")])
def test_rejected(fuel, year):
    assert conversion_problems(fuel, year)


def test_one_ref_covers_both_values():
    cols = ["Fuel", "Fuel [ref]", "Grade", "Grade [ref]", "PreviousFuel", "ConversionYear", "Conversion [ref]"]
    pair = next(p for p in discover_ref_pairs(cols) if p["ref_col"] == "Conversion [ref]")
    assert pair["value_cols"] == ["PreviousFuel", "ConversionYear"]
    assert pair["primary_value_col"] == "PreviousFuel"
