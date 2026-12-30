"""The duplicates tab: `duplicates.json` in a staging dir becomes one card per group (review_app/duplicates.py)."""
import json

import pytest

import duplicates
import review_data as rd
import staged_store
from review_fixture import SCOPE, make_scope


def _groups(**call):
    c = {"action": "delete", "row_id": "P9002", "live_row": 5, "name": "Beta", "duplicate_of": ["P9001"], "why": "Same line."}
    c.update(call)
    return [{"id": "p9002-p9001", "label": "Alpha", "match_keys": ["name"], "why": "Entered twice.", "sources": ["http://new.example/b"],
             "confidence": "Y", "calls": [c]}]


def _build(tmp_path, groups):
    s = make_scope(tmp_path)
    d = s["root"] / "russia-gas" / "staging" / "duplicates-x"
    d.mkdir()
    (d / "duplicates.json").write_text(json.dumps({"meta": {"commodity": "gas", "scope": SCOPE}, "groups": groups}))
    data, stats = rd.build([s["qc"], s["deep"], d], "Russia", "gas", data_dir=s["data"], root=s["root"])
    return {p["pid"]: p for p in data["pipelines"]}, stats, d


def test_a_group_is_one_card_with_its_rows_side_by_side(tmp_path):
    cards, _, d = _build(tmp_path, _groups())
    p = cards["dup:p9002-p9001"]
    assert p["dup"] is True and p["name"] == "Alpha" and p["dup_pids"] == ["P9002", "P9001"] and p["lines"] == []
    it, = p["items"]
    assert it["kind"] == "dedupe" and it["key"].endswith("::P9002|5|__DEDUPE__:p9002-p9001:0") and not it["reviewed"]
    assert it["head"] == "P9002 · Beta Pipeline" and it["keep_rows"] == [4]
    assert [(r["role"], r["pid"], r["row"]) for r in it["compare"]] == [("drop", "P9002", 5), ("keep", "P9001", 4)]
    assert {"column": "Status", "value": "proposed", "kept": ["operating"]} in it["loses"]
    # the two rows keep their own cards, with the ordinary suggestions
    assert cards["P9002"]["lines"] and cards["P9001"]["lines"]
    assert staged_store.TRACKER_WIDE and d.name in it["dir"]


def test_a_row_that_left_the_sheet_says_so(tmp_path):
    cards, _, _ = _build(tmp_path, _groups(row_id="P9999", live_row=99, name="Gone"))
    it, = cards["dup:p9002-p9001"]["items"]
    assert it["backend_resolved"] == "P9999 is no longer in the sheet" and it["head"] == "P9999 · Gone"
    assert "loses" not in it


@pytest.mark.parametrize("call, msg", [({"action": "merge"}, "unknown action"), ({"duplicate_of": []}, "names no row to keep")])
def test_a_call_the_page_cannot_draw_is_an_error(call, msg):
    with pytest.raises(ValueError, match=msg):
        list(duplicates.records({"groups": _groups(**call)}))


def test_only_a_concern_naming_the_other_row_is_covered():
    groups = [{"P9001", "P9002"}]
    rec = {"concern_type": "duplicate", "recommendation": "Same as P9002."}
    assert duplicates.covers(rec, "P9001", groups)
    assert not duplicates.covers(dict(rec, recommendation="Same as P9004."), "P9001", groups)
    assert not duplicates.covers(dict(rec, concern_type="spec"), "P9001", groups)
    assert not duplicates.covers(rec, "P9004", groups)


def test_equal_numbers_and_shared_refs_are_not_losses():
    drop = {"Diameter": "24.00", "Capacity": "10", "RouteAccuracy": "no route", "Length [ref]": "http://a.example/1, http://a.example/2"}
    keep = {"Diameter": "24", "Capacity": "", "RouteAccuracy": "low", "Status [ref]": "http://a.example/1"}
    assert duplicates._loses(drop, [keep], list(drop)) == [
        {"column": "Capacity", "value": "10", "kept": []}, {"column": "Length [ref]", "value": "http://a.example/2", "kept": []}]
