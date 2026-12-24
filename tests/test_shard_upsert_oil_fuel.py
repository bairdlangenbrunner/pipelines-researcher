"""shard_upsert judges an oil/NGL batch against the oil/NGL fuel words, never the gas list (2026-12-24, P6471)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import shard_upsert as u  # noqa: E402
from merge_qc import Sheet  # noqa: E402

UNIT = {"project_id": "P1", "ref_col": "Fuel [ref]", "class": "MISSING_VALUE", "sheet_row": 5}
SHARD = {"project_id": "P1", "fills": [{
    "ref_col": "Fuel [ref]", "sheet_row": 5, "class_in": "FILL", "class_out": "REFS_ADDED", "tier": "high",
    "values": {"Fuel": "NGL"}, "proposed_refs": ["https://example.org/a"], "researcher_notes": "States natural gas liquids.",
    "verifications": [{"url": "https://example.org/a", "ok": True, "contains_value": True, "name_found": True, "note": "x"}]}]}
ROW = {"ProjectID": "P1", "Fuel": "", "Fuel [ref]": "", "StartLocation [ref]": ""}


def tab(*extra):
    """A one-row snapshot. Only the gas tab has CapacityBcm/y, which is how the check tells the two apart."""
    cols = set(ROW) | set(extra)
    return Sheet(cols, {("P1", 5): ROW}, {}, {"P1": ROW}, {"Fuel [ref]": ["Fuel"]}, {"Fuel [ref]": "Fuel"})


def line(monkeypatch, tmp_path, sheet):
    (tmp_path / "worklist.json").write_text(json.dumps({"units": [UNIT]}))
    monkeypatch.setattr(u, "load_units", lambda staging: {"P1": [UNIT]})
    monkeypatch.setattr(u, "load_scope_sheet", lambda staging: sheet)
    return u.progress_line(tmp_path, "P1", SHARD)


def test_ngl_fuel_is_fine_in_an_oil_batch(monkeypatch, tmp_path):
    good = line(monkeypatch, tmp_path, tab())
    assert "1/1" in good
    assert "unmergeable" not in good


def test_ngl_fuel_still_blocks_in_a_gas_batch(monkeypatch, tmp_path):
    assert "unmergeable" in line(monkeypatch, tmp_path, tab("CapacityBcm/y"))
