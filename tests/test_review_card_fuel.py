"""The Fuel a review card carries for the page's fuel filter (review_data._card_fuel)."""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "review_app"))
import review_data  # noqa: E402


def entry(**rec):
    return SimpleNamespace(rec=rec)


def test_sheet_rows_win_and_repeats_collapse():
    rows = [(5, {"Fuel": "oil"}), (6, {"Fuel": "NGL, oil products"}), (7, {"Fuel": "oil"})]
    assert review_data._card_fuel(rows, [entry(values={"Fuel": "NGL"})]) == "oil, NGL, oil products"


def test_a_new_row_uses_its_proposed_fuel():
    assert review_data._card_fuel([], [entry(values={"Fuel": "NGL"})]) == "NGL"
    assert review_data._card_fuel([], [entry(fuel="oil")]) == "oil"


def test_nothing_recorded_is_blank():
    assert review_data._card_fuel([(5, {"Fuel": ""})], [entry(values=None), entry(values=["x"])]) == ""
