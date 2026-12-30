"""review_data.build against the review_fixture scope."""
import json
from collections import Counter

import pytest

import review_data as rd
from build_ref_workbook import _annotate_kept_refs, _ref_cell_text
from review_fixture import OWN_NAME, SNAP_NAME, make_scope


@pytest.fixture
def built(tmp_path):
    s = make_scope(tmp_path)
    data, stats = rd.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    return data, stats, s


def _all(data):
    return [(p, o, g) for p in data["pipelines"] for g, objs in (("line", p["lines"]), ("item", p["items"]))
            for o in objs]


def _find(data, pid, kind, **kw):
    hits = [o for p, o, _ in _all(data) if p["pid"] == pid and o["kind"] == kind
            and all(o.get(k) == v for k, v in kw.items())]
    return hits


def test_every_kind_once_with_the_right_key(built):
    data, stats, s = built
    kinds = Counter(o["kind"] for _, o, _ in _all(data))
    for k in rd.LINE_KINDS + rd.ITEM_KINDS:
        assert k == "dedupe" or kinds[k] >= 1, k        # duplicates.json has its own tests (test_review_duplicates.py)
    # the lone record that fits no kind is kept and counted, not dropped
    assert kinds["other"] == 1
    keys = [o["key"] for _, o, _ in _all(data)]
    assert len(keys) == len(set(keys))
    ref = _find(data, "P9001", "ref")[0]
    assert ref["key"] == "batches/russia-gas/staging/deepsweep-x::P9001|4|Status [ref]" or \
        ref["key"].endswith("::P9001|4|Status [ref]")
    assert _find(data, "P9002", "status")[0]["key"].endswith("::P9002|5|__STATUS__")
    assert _find(data, "P9004", "route")[0]["key"].endswith("|__ROUTE__")
    # sheet-vs-wiki diffs are not review-app items (Baird 2026-10-02): left out, counted
    assert not _find(data, "P9004", "wikidiff") and not _find(data, "P9001", "wikidiff")
    assert not any(i["kind"] == "wikidiff" for p in data["pipelines"] for i in p["items"])
    assert stats["wikidiff_skipped"] == 3           # deepsweep-x P9004 + the qc dir's carried copy + P9001 Owner
    assert _find(data, "P9004", "routeqc", check="length_ratio")
    assert _find(data, "P9001", "concern")[0]["key"].endswith("|__VALIDITY__:attribution")
    assert _find(data, "scope", "escalation")[0]["key"].split("::")[1].startswith("scope|")
    assert _find(data, "P9002", "flag")


def test_dedupe_puts_qc_dir_in_also_in(built):
    data, stats, s = built
    ref = _find(data, "P9001", "ref")[0]
    assert ref["dir"].endswith("deepsweep-x")            # primary is the non-assembled dir
    assert any(d.endswith("/qc") for d in ref["also_in"])
    # extras only the handoff carries stay with the qc dir
    extra = _find(data, "P9004", "routeqc", check="null_geometry")[0]
    assert extra["dir"].endswith("/qc") and extra["also_in"] == []
    assert stats["deduped"] >= 3        # ref, fill, concern carried into qc (the carried wiki diff is skipped before dedupe)


def test_prior_and_actions_files_ignored(built):
    data, stats, s = built
    pids = {p["pid"] for p in data["pipelines"]}
    assert "P9099" not in pids and "P9098" not in pids


def test_na_row_dropped(tmp_path):
    s = make_scope(tmp_path)
    import json
    f = s["deep"] / "staged_resolutions.json"
    d = json.loads(f.read_text())
    d["resolutions"].append(dict(d["resolutions"][0], project_id="P9003", sheet_row=6))
    f.write_text(json.dumps(d))
    data, stats = rd.build([s["deep"], s["qc"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    assert "P9003" not in {p["pid"] for p in data["pipelines"]}
    assert stats["dropped_na"] == 1


def test_multi_row_pid_is_one_card_with_two_segments(built):
    data, _, _ = built
    cards = [p for p in data["pipelines"] if p["pid"] == "P9004"]
    assert len(cards) == 1
    assert [s["sheet_row"] for s in cards[0]["segments"]] == [7, 8]
    assert [s["segment"] for s in cards[0]["segments"]] == ["Seg A", "Seg B"]


def test_sheet_row_re_resolved(built):
    data, stats, _ = built
    fill = _find(data, "P9002", "fill")[0]
    assert fill["sheet_row"] == 5 and fill["sheet_row_moved"] is True   # staged as 99
    assert _find(data, "P9001", "ref")[0]["sheet_row_moved"] is False
    assert stats["moved"] >= 1
    # the key carries the re-resolved row, so a stale staged number cannot fork it
    assert "|5|" in fill["key"]


def test_in_backend_for_already_applied_line(built):
    data, _, _ = built
    applied = _find(data, "P9005", "fill")[0]
    assert applied["in_backend"] is True
    assert _find(data, "P9002", "fill")[0]["in_backend"] is False
    assert _find(data, "P9001", "ref")[0]["in_backend"] is False


def test_default_accept_iff_high(built):
    data, _, _ = built
    lines = [o for _, o, g in _all(data) if g == "line"]
    assert lines
    for l in lines:
        assert l["default"] == ("accept" if l["tier"] == "high" else "hold"), l["key"]
    assert _find(data, "P9001", "ref")[0]["default"] == "hold"      # medium
    assert _find(data, "P9002", "fill")[0]["default"] == "accept"   # high
    for _, o, g in _all(data):
        if g == "item":
            assert o["default"] is None and o["call"] is None
        else:
            assert o["decision"] is None and o["reviewed"] is False


def test_oo_current_values_from_owners_snapshot(built):
    data, _, _ = built
    oo = _find(data, "P9001", "oo")[0]
    assert oo["tab"] == "operators_owners"
    assert oo["current"] == {"Owner1": "OldCo"}
    assert oo["current_ref"] == "http://owners-old.example/x"
    assert oo["proposed_values"] == {"Owner1": "NewCo"}
    assert oo["tracker_sheet_row"] == 4


def test_ref_cell_text_matches_workbook_composer(built):
    data, _, s = built
    import json
    recs = json.loads((s["deep"] / "staged_resolutions.json").read_text())["resolutions"]
    _annotate_kept_refs(recs, s["deep"])
    want = _ref_cell_text(recs[0])
    got = _find(data, "P9001", "ref")[0]["ref_cell_text"]
    assert got == want
    # the blocked-not-dead current URL is kept alongside the proposal
    assert "http://old.example/a" in got and "http://new.example/b" in got


def test_sort_order(built):
    data, _, _ = built
    pids = [p["pid"] for p in data["pipelines"]]
    real = [p for p in pids if p.startswith("P9")]
    assert real == sorted(real)                      # snapshot row order == pid order here
    assert pids[-2:] == ["new:new-one", "scope"] or pids[-1] == "scope"
    assert pids.index("scope") > pids.index("new:new-one") > pids.index("P9005")
    # lines follow snapshot column order (Status before Capacity), items come after lines
    p2 = next(p for p in data["pipelines"] if p["pid"] == "P9002")
    cols = [l["column"] for l in p2["lines"]]
    cidx = data["columns"].index
    assert cidx("Status") < cidx("Capacity") and cols.index("Status") < cols.index("Capacity")
    assert [i["kind"] for i in p2["items"]] == sorted((i["kind"] for i in p2["items"]),
                                                      key=rd.ITEM_KINDS.index)


def test_exclude_pids_and_cli(tmp_path):
    s = make_scope(tmp_path)
    out = tmp_path / "out.json"
    rd.main(["--country", "Russia", "--commodity", "gas", "--exclude-pids", "P9001",
             "--batches-root", str(s["root"]), "--data-dir", str(s["data"]), "--out", str(out)])
    import json
    data = json.loads(out.read_text())
    assert "P9001" not in {p["pid"] for p in data["pipelines"]}
    assert data["scope"]["snapshot"] == SNAP_NAME


# ---- one card per status call: the agreeing Status [ref] record folds into the status line ----

def _with_status_partner(tmp_path, status="construction", refs=("http://third.example/c",), ref_col="Status [ref]"):
    import json
    from review_fixture import _rec
    s = make_scope(tmp_path)
    f = s["deep"] / "staged_resolutions.json"
    doc = json.loads(f.read_text())
    doc["resolutions"].append(_rec(
        "P9002", 5, ref_col, "FILL", "REFS_ADDED", value_cols=["Status"], primary_value_col="Status",
        values={"Status": status}, proposed_refs=list(refs), tier="medium", independent=True,
        researcher_notes="refs leg note",
        verifications=[{"url": refs[0], "ok": True, "name_found": True, "note": "says it is being built"}]))
    f.write_text(json.dumps(doc))
    data, stats = rd.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    return data, stats, s


def test_agreeing_status_ref_record_folds_into_the_status_line(tmp_path):
    data, stats, _ = _with_status_partner(tmp_path)
    (st,) = _find(data, "P9002", "status")
    assert not _find(data, "P9002", "fill", ref_col="Status [ref]")          # no card of its own
    assert stats["status_covers"] == 1 and len(st["covers"]) == 1
    c = st["covers"][0]
    assert c["key"].endswith("|5|Status") and c["key"] != st["key"]
    assert (c["kind"], c["ref_col"], c["class_out"], c["notes"]) == ("fill", "Status [ref]", "REFS_ADDED", "refs leg note")
    assert c["decision"] is None
    assert st["proposed_refs"] == ["http://new.example/b", "http://other.example/z", "http://third.example/c"]
    assert all(u in st["ref_cell_text"] for u in st["proposed_refs"])
    assert st["publishers"] == 3
    assert "http://third.example/c" in {v["url"] for v in st["verifications"]}
    assert "folded into their status line: 1" in rd.summary(data, stats)


def test_same_refs_partner_adds_no_refs(tmp_path):
    data, _, _ = _with_status_partner(tmp_path, refs=("http://new.example/b",))
    (st,) = _find(data, "P9002", "status")
    assert len(st["covers"]) == 1
    assert st["proposed_refs"] == ["http://new.example/b", "http://other.example/z"]


def test_partner_with_another_status_or_another_cell_stays_its_own_card(tmp_path):
    data, stats, _ = _with_status_partner(tmp_path, status="proposed")        # supports the CURRENT status
    (st,) = _find(data, "P9002", "status")
    assert "covers" not in st and stats["status_covers"] == 0
    assert len(_find(data, "P9002", "fill", ref_col="Status [ref]")) == 1
    (tmp_path / "b").mkdir()
    data, stats, _ = _with_status_partner(tmp_path / "b", ref_col="StartYear1 [ref]")
    assert stats["status_covers"] == 0 and "covers" not in _find(data, "P9002", "status")[0]


def test_multi_country_tags_cards_and_splits_scope_card(tmp_path):
    s = make_scope(tmp_path)
    one, _ = rd.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    data, _ = rd.build([s["qc"], s["deep"]], ["Russia", "United States"], "gas", data_dir=s["data"],
                       root=s["root"], dir_country={s["deep"]: "United States", s["qc"]: "Russia"})
    assert data["scope"]["countries"] == ["Russia", "United States"]
    assert all(p["scope_countries"] for p in data["pipelines"])
    assert {c for p in data["pipelines"] for c in p["scope_countries"]} <= {"Russia", "United States"}
    # same keys as the single-country build: decisions made before stay attached
    keys = lambda d: sorted(o["key"] for p, o, _ in _all(d))
    assert keys(data) == keys(one)
    esc = [p for p in data["pipelines"] if p["pid"] == "scope"
           and any(i["kind"] == "escalation" for i in p["items"])]
    assert len(esc) == 1 and esc[0]["scope_countries"] == ["United States"]
    assert all(p["scope_countries"] == ["Russia"] for p in rd.build(
        [s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])[0]["pipelines"])


def test_country_status_drops_only_all_decided_countries(tmp_path):
    import json
    s = make_scope(tmp_path)
    dc = {s["deep"]: "United States", s["qc"]: "Russia"}
    kw = dict(data_dir=s["data"], root=s["root"], dir_country=dc)
    data, _ = rd.build([s["qc"], s["deep"]], ["Russia", "United States"], "gas", **kw)
    cs = {c["country"]: c for c in data["scope"]["country_status"]}
    assert not cs["Russia"]["done"] and not cs["United States"]["done"]
    assert cs["Russia"]["open_lines"] + cs["Russia"]["open_items"] > 0
    # a person decides every United States (deep dir) line and asked item
    recs = [{"key": o["key"], "dir": o["dir"], "reviewer": "Baird",
             **({"decision": "reject"} if g == "line" else {"call": "dismissed"})}
            for p, o, g in _all(data) if o["dir"].endswith("deepsweep-x") and o["kind"] not in rd.INFO_KINDS]
    (s["deep"] / "review_log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    kept, stats = rd.build([s["qc"], s["deep"]], ["Russia", "United States"], "gas", drop_done=True, **kw)
    cs = {c["country"]: c for c in kept["scope"]["country_status"]}
    assert cs["United States"]["done"] and cs["United States"]["hidden"] and not cs["Russia"]["hidden"]
    assert stats["done_dropped"] >= 1
    # US-only cards go; a card Russia shares stays whole
    assert kept["pipelines"] and all("Russia" in p["scope_countries"] for p in kept["pipelines"])
    # without drop_done nothing goes; status is still reported
    full, _ = rd.build([s["qc"], s["deep"]], ["Russia", "United States"], "gas", **kw)
    assert len(full["pipelines"]) == len(kept["pipelines"]) + stats["done_dropped"]
    assert not any(c["hidden"] for c in full["scope"]["country_status"])


def test_fill_key_names_every_proposed_column(built):
    # P9002 proposes Capacity AND CapacityUnits -> both in the key; P9005 proposes Capacity alone.
    data, _, _ = built
    assert _find(data, "P9002", "fill")[0]["key"].endswith("::P9002|5|Capacity+CapacityUnits")
    assert _find(data, "P9005", "fill")[0]["key"].endswith("::P9005|9|Capacity")
    # the column with the ONLY changed value is in the key even when it is not the primary one
    r = {"ref_col": "Proposal [ref]", "value_cols": ["ProposalYear", "ProposalMonth"],
         "primary_value_col": "ProposalYear", "values": {"ProposalYear": "", "ProposalMonth": "9"}}
    assert rd._colid(r, "fill") == "ProposalMonth"
    r["values"]["ProposalYear"] = "2023"
    assert rd._colid(r, "fill") == "ProposalYear+ProposalMonth"
    assert rd._colid(dict(r, class_in="FILL"), "unresolved") == "ProposalYear+ProposalMonth"
    assert rd._colid(dict(r, values={}), "fill") == "ProposalYear"       # nothing proposed: the primary, as before


# ---- concerns attached to lines as rivals / corroboration (2026-10-01) -----------------------

def _with_concern(tmp_path, contested, concern_in_qc=True):
    """Rewrite the P9001 concern's `contested` in the staged JSON (build-time normalization is under test)."""
    import json
    s = make_scope(tmp_path)
    for d in ((s["deep"], s["qc"]) if concern_in_qc else (s["deep"],)):
        f = d / "staged_resolutions.json"
        doc = json.loads(f.read_text())
        for r in doc["resolutions"]:
            if r.get("ref_col") == "__VALIDITY__" and r["project_id"] == "P9001":
                r["contested"] = contested
        f.write_text(json.dumps(doc))
    data, stats = rd.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    return data, stats


def test_identity_concern_never_agrees_but_can_still_be_a_rival(tmp_path):
    """P2583, 2026-12-30: an accepted start year must not close "is this row the right pipeline?"."""
    import json
    s = make_scope(tmp_path)
    for d in (s["deep"], s["qc"]):
        f = d / "staged_resolutions.json"
        doc = json.loads(f.read_text())
        for r in doc["resolutions"]:
            if r.get("ref_col") == "__VALIDITY__" and r["project_id"] == "P9001":
                r["concern_type"], r["contested"] = "duplicate", {"Status": "operating", "Owner1": "OldCo"}
        f.write_text(json.dumps(doc))
    data, stats = rd.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    (st,), (oo,) = _find(data, "P9001", "ref", column="Status"), _find(data, "P9001", "oo")
    assert "rivals" not in st                                   # same value: no "concern agrees", nothing to dismiss
    assert oo["rivals"][0]["cols"] == {"Owner1": "OldCo"}       # a different candidate is still offered
    assert (stats["rivals"], stats["corroborations"]) == (1, 0)


def test_blank_candidate_is_a_note_never_a_rival(built):
    data, stats, _ = built
    (c,) = _find(data, "P9001", "concern")
    assert c["contested"] == {"Status": ""} and "rival_lines" not in c
    assert all("rivals" not in l for p in data["pipelines"] for l in p["lines"])
    assert (stats["rivals"], stats["corroborations"]) == (0, 0)


def test_dict_shaped_contested_is_normalized_and_becomes_a_rival(tmp_path):
    data, stats = _with_concern(tmp_path, {"Status": {"sheet_value": "operating", "corrected_value": "suspended"},
                                           "Owner1": ["x"], "Length": None})
    (c,) = _find(data, "P9001", "concern")
    assert c["contested"] == {"Status": "suspended", "Owner1": "", "Length": ""}
    (st,) = _find(data, "P9001", "ref", column="Status")
    (rv,) = st["rivals"]
    assert (rv["key"], rv["cols"], rv["agrees"], rv["value"], rv["concern_type"]) == \
        (c["key"], {"Status": "suspended"}, [], "suspended", "attribution")
    assert rv["text"] and isinstance(rv["refs"], list)
    (oo,) = _find(data, "P9001", "oo")
    assert "rivals" not in oo                                   # Owner1 candidate is blank: nothing to take
    assert c["rival_lines"] == [st["key"]]
    assert (stats["rivals"], stats["corroborations"]) == (1, 0)


def test_agreeing_candidate_is_corroboration_and_differing_one_a_rival(tmp_path):
    data, stats = _with_concern(tmp_path, {"Status": "operating", "Owner1": "OldCo"})
    (c,) = _find(data, "P9001", "concern")
    (st,), (oo,) = _find(data, "P9001", "ref", column="Status"), _find(data, "P9001", "oo")
    assert st["rivals"] == [dict(st["rivals"][0], cols={}, agrees=["Status"], value="")]
    assert oo["rivals"][0]["cols"] == {"Owner1": "OldCo"} and oo["rivals"][0]["value"] == "OldCo"
    assert c["rival_lines"] == [st["key"], oo["key"]]
    assert (stats["rivals"], stats["corroborations"]) == (1, 1)
    assert rd.rival_value({"Owner1": "OldCo"}) == "OldCo"
    assert rd.rival_value({"Capacity": "7", "CapacityUnits": "bcm/y"}) == "Capacity=7; CapacityUnits=bcm/y"


# ---- severity (milestone 9, Baird 2026-10-02): what the line does to the cells, never its kind ----
def test_severity_is_what_the_line_does_to_the_cells(built):
    data, stats, s = built
    # a ref-kind REFS_ADDED proposing the sheet's own status: refs only -> minor
    (st,) = _find(data, "P9001", "ref", column="Status")
    assert (st["severity"], st["ops"]) == ("minor", ["refs"])
    # a fill over a blank cell -> major, even though its refs ride along
    (cap,) = _find(data, "P9002", "fill", column="Capacity")
    assert cap["severity"] == "major" and cap["ops"][0] == "fill"
    # status, route and new row are decisions in themselves
    assert _find(data, "P9002", "status")[0]["severity"] == "major"
    assert _find(data, "P9004", "route")[0]["severity"] == "major"
    nrs = [o for p, o, _ in _all(data) if o["kind"] == "new_row"]
    assert nrs and all((nr["severity"], nr["ops"]) == ("major", ["new_row"]) for nr in nrs)
    # an owners-tab line that CHANGES Owner1 (OldCo -> NewCo) -> major
    (oo,) = _find(data, "P9001", "oo")
    assert oo["severity"] == "major" and "change" in oo["ops"]
    # every line carries both fields
    assert all("severity" in o and "ops" in o for p, o, g in _all(data) if g == "line")


def test_severity_rival_never_promotes_a_ref_only_line(tmp_path):
    # a concern on Status with a differing candidate rides as a rival; the line still only adds a ref
    data, stats = _with_concern(tmp_path, {"Status": "mothballed", "Owner1": "OldCo"})
    (st,) = _find(data, "P9001", "ref", column="Status")
    assert st["rivals"] and st["rivals"][0]["value"] == "mothballed"
    assert st["severity"] == "minor"


@pytest.mark.parametrize("line, want", [
    # same value confirmed as recorded (rule 4(e)) + a new ref: minor
    ({"kind": "fill", "class_out": "REFS_ADDED", "current": {"Capacity": "7.5"}, "proposed_values": {"Capacity": "7.50"},
      "current_ref": "", "proposed_refs": ["http://a/x"], "ref_cell_text": "http://a/x"}, ("minor", ["refs"])),
    # blank -> value: major fill
    ({"kind": "fill", "class_out": "REFS_ADDED", "current": {"Capacity": ""}, "proposed_values": {"Capacity": "7.5"},
      "current_ref": "", "proposed_refs": ["http://a/x"], "ref_cell_text": "http://a/x"}, ("major", ["fill", "refs"])),
    # value -> different value: major change
    ({"kind": "fill", "class_out": "REFS_ADDED", "current": {"LengthKnown": "842"}, "proposed_values": {"LengthKnown": "845"},
      "current_ref": "http://old/", "proposed_refs": ["http://a/x"], "ref_cell_text": "http://old/, http://a/x"}, ("major", ["change", "refs"])),
    # value -> blank (clear): major
    ({"kind": "fill", "class_out": "REFS_ADDED", "current": {"Diameter": "42"}, "proposed_values": {"Diameter": ""},
      "current_ref": "", "proposed_refs": [], "ref_cell_text": ""}, ("major", ["clear"])),
    # a different ref for the SAME value is minor, whatever the verdict says about the old one
    ({"kind": "ref", "class_out": "REF_UNSUPPORTED", "current": {"Capacity": "7.5"}, "proposed_values": {},
      "current_ref": "http://old/", "proposed_refs": ["http://new/"], "ref_cell_text": "http://old/, http://new/"}, ("minor", ["refs"])),
    # re-verified, nothing added or dropped: minor
    ({"kind": "ref", "class_out": "REVERIFIED", "current": {}, "proposed_values": {},
      "current_ref": "http://old/", "proposed_refs": [], "ref_cell_text": "http://old/"}, ("minor", ["refs"])),
    # the paste text leaves a once-working URL out (a confirmed 404/410, or a dir with no worklist):
    # push is additive while the value stands, so the line still only adds a ref -> minor
    ({"kind": "ref", "class_out": "REFS_ADDED", "current": {}, "proposed_values": {},
      "current_ref": "http://old/", "proposed_refs": ["http://a/x"], "ref_cell_text": "http://a/x"}, ("minor", ["refs"])),
    # every proposed URL is already in the cell (in_backend): nothing to do, minor
    ({"kind": "ref", "class_out": "REFS_ADDED", "current": {}, "proposed_values": {},
      "current_ref": "http://old/, http://a/x", "proposed_refs": ["http://a/x"], "ref_cell_text": "http://old/, http://a/x"}, ("minor", [])),
    # status / route by kind, whatever the cells say
    ({"kind": "status", "class_out": "STALE", "current": {"Status": "proposed"}, "proposed_values": {},
      "current_ref": "", "proposed_refs": [], "ref_cell_text": ""}, ("major", ["status"])),
])
def test_severity_table(line, want):
    ops = rd.line_ops(line)
    assert (rd.severity(dict(line, ops=ops)), ops) == want
    assert rd.severity(line) == want[0]        # without precomputed ops too


def test_unreadable_or_unsupported_ref_with_no_replacement_is_a_concern_not_a_line():
    # Baird 2026-10-02: research never proposes removing a ref; with nothing to add, a person checks it
    for co in ("REF_UNSUPPORTED", "REF_BLOCKED", "DEAD_LINK"):
        r = {"project_id": "P9001", "ref_col": "Proposal [ref]", "class_in": "HAS_REF", "class_out": co,
             "proposed_refs": [], "values": {"ProposalYear": "2013"}}
        assert rd.classify(r) == ("item", "concern")
        assert rd._colid(r, "concern") == "ref-check:Proposal [ref]"
        r2 = dict(r, proposed_refs=["http://new/"])
        assert rd.classify(r2) == ("line", "ref")          # a replacement URL keeps it a (minor) line
    e = rd.Entry("item", "concern", "P9001", r, "d", "resolutions", "ref-check:Proposal [ref]", 0)
    e.sheet_row, e.moved = 4, False
    it = rd._item(e)
    assert it["concern_type"] == "ref_unverified" and it["key"].endswith("|ref-check:Proposal [ref]")
    assert "stays on the sheet" in it["recommendation"]


def test_routeqc_and_recon_dirs_are_left_out_by_default(tmp_path, monkeypatch):
    monkeypatch.setattr(rd, "SKIP_ROUTEQC", True)
    monkeypatch.setattr(rd, "SKIP_RECON_DIRS", True)
    s = make_scope(tmp_path)
    data, stats = rd.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    assert not _find(data, "P9004", "routeqc")
    assert stats["routeqc_skipped"] > 0
    recon = s["deep"].parent / "recon-gulfpub-20260101"
    recon.mkdir()
    es, _, _, skipped = rd._load_dir(recon, s["root"], 0)
    assert es == [] and skipped["recon"] == 1


# ---------------------------------------------------------------- owner-style update stores (tracker-wide)
def test_style_store_is_tracker_wide_and_invisible_to_country_discovery(tmp_path):
    s = make_scope(tmp_path)
    dirs, dc = rd._country_dirs(["Russia"], "gas", s["root"])
    assert s["style"].resolve() not in {d.resolve() for d in dirs}          # no country: never a Russia dir
    dirs, dc = rd._country_dirs(["Russia", "*"], "gas", s["root"])
    assert dc[s["style"].resolve()] == "*" and dc[s["deep"].resolve()] == "Russia"
    dirs, dc = rd._country_dirs(["*"], "oil", s["root"])                     # either commodity finds it
    assert [d.resolve() for d in dirs] == [s["style"].resolve()]


def test_style_store_builds_name_cards_of_oo_lines(tmp_path):
    s = make_scope(tmp_path)
    data, stats = rd.build([s["style"]], "*", "gas", data_dir=s["data"], root=s["root"])
    assert stats["owners_snapshot"] == OWN_NAME and stats["updates_skipped"] == 0
    cards = {p["pid"]: p for p in data["pipelines"]}
    assert list(cards) == ["name:Dup Co", "name:OldCo"]                       # most cells first
    old = cards["name:OldCo"]
    assert old["name"] == "OldCo \u2192 OldCo Ltd" and old["segments"] == [] and old["country"] == ""
    assert old["commodity"] == "both" and old["scope_countries"] == ["*"]
    assert old["name_card"] == {"from": "OldCo", "to": ["OldCo Ltd"], "cells": 1, "pids": 1, "clears": 0,
                                "basis": ["alias"], "entity_id": ["E1"], "aliases": ["OC"], "columns": ["Owner1"]}
    (l,) = old["lines"]
    assert l["kind"] == "oo" and l["style_only"] and l["pid"] == "P9001" and l["tab"] == "operators_owners"
    assert l["key"].endswith("update-owner-style-x::P9001|3|oo:Owner1:style")
    assert (l["sheet_row"], l["tracker_sheet_row"], l["sheet_row_moved"]) == (3, 4, False)   # owners row, tracker row
    assert l["current"] == {"Owner1": "OldCo"} and l["proposed_values"] == {"Owner1": "OldCo Ltd"}
    assert not l.get("ref_col") and l["proposed_refs"] == []                   # a spelling carries no URL
    assert l["tier"] == "high" and l["default"] == "accept" and l["severity"] == "major"
    assert l["pipeline_name"] == "Alpha Pipeline" and l["name_group"] == "OldCo" and l["action"] == "change"
    dup = cards["name:Dup Co"]
    assert dup["name_card"]["cells"] == 2 and dup["name_card"]["clears"] == 1 and dup["name_card"]["to"] == ["Dup Co Ltd"]
    by_col = {l["column"]: l for l in dup["lines"]}
    assert by_col["Owner1"]["proposed_values"] == {"Owner1": "Dup Co Ltd"} and by_col["Owner1"]["tier"] == "medium"
    clear = by_col["Owner2"]
    assert clear["proposed_values"] == {"Owner2": ""} and clear["current"] == {"Owner2": "Dup Co"}
    assert clear["action"] == "clear" and "clear" in clear["ops"] and "fill" not in clear["ops"]
    assert clear["notes"].startswith("The cell is cleared.")
    assert data["scope"]["countries"] == ["*"]
    assert rd.summary(data, stats)                                             # prints without a KeyError


def test_style_store_sits_beside_country_dirs_in_one_dataset(tmp_path):
    s = make_scope(tmp_path)
    dirs, dc = rd._country_dirs(["Russia", "*"], "gas", s["root"])
    data, stats = rd.build(dirs, ["Russia", "*"], "gas", data_dir=s["data"], root=s["root"], dir_country=dc)
    pids = [p["pid"] for p in data["pipelines"]]
    assert "P9001" in pids and "name:OldCo" in pids and pids.index("P9001") < pids.index("name:OldCo")
    # the deep sweep's Owner1 line on P9001 and the style line on the same cell are two lines, not one
    oo = _find(data, "P9001", "oo")
    assert len(oo) == 1 and oo[0]["proposed_values"] == {"Owner1": "NewCo"}
    style = [l for p in data["pipelines"] if p["pid"] == "name:OldCo" for l in p["lines"]]
    assert len(style) == 1 and style[0]["pid"] == "P9001"
    assert {c["country"] for c in data["scope"]["country_status"]} == {"Russia", "*"}


def test_ref_line_echoing_its_research_snapshot_is_dropped_once_the_sheet_moved(tmp_path):
    """A HAS_REF / MISSING_REF record copies the value it checked. When that value was the sheet's at
    research time and the sheet has since moved, the line would offer a change BACK (P5905 StartYear1
    2027 -> 2026); it is dropped. A ref record whose value differed at research time is a real
    proposal and stays."""
    import csv
    import json
    from review_fixture import SCOPE, _rec
    s = make_scope(tmp_path)
    old = "GGIT_gas_snapshot_20980101.csv"            # research-time snapshot, older than the current one
    rows = list(csv.reader(open(s["data"] / SNAP_NAME, encoding="utf-8", newline="")))
    cap, pid = rows[2].index("Capacity"), rows[2].index("ProjectID")
    for r in rows[3:]:
        if r[pid] == "P9001":
            r[cap] = "8"                               # the sheet said 8 then, says 10 now
    with open(s["data"] / old, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(rows)
    d = s["root"] / "russia-gas" / "staging" / "deepsweep-y"
    d.mkdir(parents=True)
    recs = [_rec("P9001", 4, "Capacity [ref]", "HAS_REF", "REFS_ADDED", value_cols=["Capacity"],
                 primary_value_col="Capacity", values={"Capacity": "8"}, proposed_refs=["http://echo.example/c"],
                 tier="high"),
            _rec("P9002", 5, "Capacity [ref]", "MISSING_REF", "REFS_ADDED", value_cols=["Capacity"],
                 primary_value_col="Capacity", values={"Capacity": "3"}, proposed_refs=["http://real.example/c"],
                 tier="high")]
    (d / "staged_resolutions.json").write_text(json.dumps({"meta": {"mode": "deepsweep", "commodity": "gas",
        "scope": dict(SCOPE, csv=old), "generated": "2099-01-02"}, "resolutions": recs}))
    data, stats = rd.build([d], "Russia", "gas", data_dir=s["data"], root=s["root"])
    assert stats["value_moved"] == 1
    assert not _find(data, "P9001", "ref")
    assert [l["proposed_values"] for l in _find(data, "P9002", "ref")] == [{"Capacity": "3"}]


def test_echo_is_dropped_when_the_research_snapshot_was_overwritten(tmp_path):
    """P7992 Cost (2026-12-25): the snapshot was pulled again after the push under the same name, so
    only the dir's worklist still holds the value the REVERIFIED record checked. A record whose value
    is not the worklist's is a real proposal and stays."""
    import json
    from review_fixture import SCOPE, _rec
    s = make_scope(tmp_path)
    d = s["root"] / "russia-gas" / "staging" / "deepsweep-y"
    d.mkdir(parents=True)
    recs = [_rec(pid, row, "Capacity [ref]", "HAS_REF", "REVERIFIED", value_cols=["Capacity"],
                 primary_value_col="Capacity", values={"Capacity": v}, proposed_refs=["http://echo.example/c"], tier="")
            for pid, row, v in (("P9001", 4, "8"), ("P9002", 5, "3"))]
    (d / "staged_resolutions.json").write_text(json.dumps({"meta": {"mode": "deepsweep", "commodity": "gas",
        "scope": dict(SCOPE, csv=SNAP_NAME), "generated": "2099-01-02"}, "resolutions": recs}))
    (d / "worklist.json").write_text(json.dumps({"units": [
        {"project_id": "P9001", "sheet_row": 4, "ref_col": "Capacity [ref]", "values": {"Capacity": "8"}},
        {"project_id": "P9002", "sheet_row": 5, "ref_col": "Capacity [ref]", "values": {"Capacity": "4"}}]}))
    data, stats = rd.build([d], "Russia", "gas", data_dir=s["data"], root=s["root"])
    assert stats["value_moved"] == 1
    assert not _find(data, "P9001", "ref")
    assert [l["proposed_values"] for l in _find(data, "P9002", "ref")] == [{"Capacity": "3"}]


def _decided_newer_copy(tmp_path, extra_refs, applied):
    """deepsweep-x holds a person's accept on P9001 Status [ref]; a newer store (deepsweep-y)
    stages the same unit again, with `extra_refs` on top."""
    import json
    import store
    from review_fixture import _deepsweep_records
    s = make_scope(tmp_path)
    newer = s["root"] / "russia-gas" / "staging" / "deepsweep-y"
    newer.mkdir(parents=True)
    rec = _deepsweep_records()[0]
    rec = dict(rec, proposed_refs=rec["proposed_refs"] + extra_refs)
    (newer / "staged_resolutions.json").write_text(json.dumps({"meta": {"mode": "deepsweep", "commodity": "gas",
        "scope": {"country": "Russia", "commodity": "gas"}, "generated": "2099-06-01"}, "resolutions": [rec]}))
    key = "batches/russia-gas/staging/deepsweep-x::P9001|4|Status [ref]"
    log = [{"key": key, "decision": "accept", "reviewer": "BL", "ts": "2099-02-01T10:00:00-04:00"}]
    if applied:
        log.append({"key": key, "decision": "accept", "reviewer": store.SYNC_REVIEWER, "ts": "2099-02-02T10:00:00-04:00"})
    (s["deep"] / "review_log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in log))
    data, stats = rd.build([newer, s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    return [o for o in _find(data, "P9001", "ref") if o["key"].endswith("|Status [ref]")]


def test_decided_copy_stays_primary_over_a_newer_same_proposal(tmp_path):
    (ref,) = _decided_newer_copy(tmp_path, [], applied=True)
    assert ref["dir"].endswith("deepsweep-x") and any(d.endswith("deepsweep-y") for d in ref["also_in"])


def test_unpushed_decision_stays_primary_over_a_newer_wider_proposal(tmp_path):
    (ref,) = _decided_newer_copy(tmp_path, ["https://example.org/more"], applied=False)
    assert ref["dir"].endswith("deepsweep-x")


def test_newer_wider_proposal_takes_over_once_the_decision_is_applied(tmp_path):
    (ref,) = _decided_newer_copy(tmp_path, ["https://example.org/more"], applied=True)
    assert ref["dir"].endswith("deepsweep-y")


def _add_geo(s):
    d = s["deep"] / "candidate_routes"
    d.mkdir()
    (d / "P9004.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"big": "x" * 50}, "geometry": {
            "type": "LineString", "coordinates": [[30.12345678, 50.1, 7.0], [31.5, 51.7654321, 7.0]]}},
        {"type": "Feature", "properties": {}, "geometry": {"type": "Point", "coordinates": [0, 0]}},
        {"type": "Feature", "properties": {}, "geometry": {"type": "Polygon", "coordinates": [
            [[0, 0], [90, 0], [90, 80], [0, 0]]]}}]}))


def test_route_line_carries_geo(tmp_path):
    s = make_scope(tmp_path)
    _add_geo(s)
    data, stats = rd.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    geo = _find(data, "P9004", "route", sheet_row=7)[0]["geo"]
    fc = geo["candidate"]
    assert fc["type"] == "FeatureCollection" and len(fc["features"]) == 1      # Point and Polygon dropped
    f = fc["features"][0]
    assert f["properties"] == {} and f["geometry"]["coordinates"] == [[30.12346, 50.1], [31.5, 51.76543]]
    assert geo["bbox"] == [30.12346, 50.1, 31.5, 51.76543]
    assert geo["file"] == "candidate_routes/P9004.geojson" and geo["length_km"] == 54.1
    assert geo["current"] is None and geo["current_length_km"] is None
    assert stats["geo_missing"] == 0


def test_route_geo_missing_file_counts(built):
    data, stats, s = built          # the fixture records a geometry_file but writes none
    assert _find(data, "P9004", "route", sheet_row=7)[0]["geo"] is None
    assert stats["geo_missing"] == 1


def test_route_geo_normalizes_shapes(tmp_path):
    line = {"type": "LineString", "coordinates": [[1.0000004, 2, 9], [3, 4]]}
    rec = {"geometry_file": "x.geojson", "length_km": 1.0}
    for name, gj in (("feature", {"type": "Feature", "properties": {"a": 1}, "geometry": line}),
                     ("bare", line)):
        p = tmp_path / f"{name}.geojson"
        p.write_text(json.dumps(gj))
        geo = rd._route_geo(p, rec)
        assert geo["candidate"]["type"] == "FeatureCollection"
        assert geo["candidate"]["features"][0]["geometry"]["coordinates"] == [[1.0, 2], [3, 4]]
        assert geo["bbox"] == [1.0, 2, 3, 4]
    p = tmp_path / "pt.geojson"
    p.write_text('{"type": "Point", "coordinates": [1, 2]}')
    assert rd._route_geo(p, rec) is None
    p.write_text("not json")
    assert rd._route_geo(p, rec) is None


def _route_state_as(monkeypatch, s, live_lines, mapped):
    """The routes-repo mirror holds `live_lines` for every PID (None: no file) and the snapshot row says mapped or not."""
    import route_state
    live = s["root"] / "routes_mirror.geojson"
    if live_lines is not None:
        live.write_text(json.dumps({"type": "LineString", "coordinates": live_lines}))
    monkeypatch.setattr(route_state.paths, "gem_route_path",
                        lambda pid, commodity=None: live if live_lines is not None else None)
    monkeypatch.setattr(route_state, "last_commit", lambda path: ("abc1234", "2026-10-21"))
    monkeypatch.setattr(route_state, "sheet_mapped", lambda row: mapped)


def test_route_already_added_is_applied_by_the_routes_repo(tmp_path, monkeypatch):
    s = make_scope(tmp_path)
    _add_geo(s)
    _route_state_as(monkeypatch, s, [[30.12345678, 50.1], [31.5, 51.7654321]], mapped=True)
    data, stats = rd.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    line = _find(data, "P9004", "route", sheet_row=7)[0]
    assert line["applied"] == line["detected_applied"] == {
        "by": "routes_repo", "at": "2026-10-21", "commit": "abc1234", "sheet": True}
    assert not line.get("route_disagree")
    assert stats["route_applied"] == 1 and stats["route_disagree"] == 0


def test_route_in_the_repo_but_not_on_the_sheet_is_held_with_the_disagreement(tmp_path, monkeypatch):
    s = make_scope(tmp_path)
    _add_geo(s)
    _route_state_as(monkeypatch, s, [[30.12345678, 50.1], [31.5, 51.7654321]], mapped=False)
    data, stats = rd.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    line = _find(data, "P9004", "route", sheet_row=7)[0]
    assert not line.get("applied") and line["default"] == "hold" and "abc1234" in line["route_disagree"]
    assert stats["route_applied"] == 0 and stats["route_disagree"] == 1


def test_route_not_in_the_repo_is_an_open_line(tmp_path, monkeypatch):
    s = make_scope(tmp_path)
    _add_geo(s)
    _route_state_as(monkeypatch, s, None, mapped=False)
    data, stats = rd.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    line = _find(data, "P9004", "route", sheet_row=7)[0]
    assert not line.get("applied") and not line.get("route_disagree")
    assert stats["route_applied"] == stats["route_disagree"] == 0


def test_route_that_differs_from_the_repo_carries_the_current_route(tmp_path, monkeypatch):
    s = make_scope(tmp_path)
    _add_geo(s)
    _route_state_as(monkeypatch, s, [[29.0, 49.0, 5.0], [32.0, 52.0]], mapped=True)
    data, _ = rd.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    geo = _find(data, "P9004", "route", sheet_row=7)[0]["geo"]
    assert geo["current"]["features"][0]["geometry"] == {"type": "LineString", "coordinates": [[29.0, 49.0], [32.0, 52.0]]}
    assert geo["current_length_km"] == 395.7                         # geodesic, one decimal
    assert geo["bbox"] == [29.0, 49.0, 32.0, 52.0]                   # covers both routes


def test_route_already_in_the_repo_sends_no_second_copy(tmp_path, monkeypatch):
    s = make_scope(tmp_path)
    _add_geo(s)
    _route_state_as(monkeypatch, s, [[30.12345678, 50.1], [31.5, 51.7654321]], mapped=True)
    data, _ = rd.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    geo = _find(data, "P9004", "route", sheet_row=7)[0]["geo"]
    assert geo["current"] is None and geo["current_length_km"] is None


def test_db_refs_keep_the_tracker_and_owners_rows_apart():
    from types import SimpleNamespace as NS
    snap = NS(by_pid={"P1": [(5, {"Status": "operating", "Status [ref]": "https://a.example/1, https://b.example/2"}),
                             (6, {"Status [ref]": "https://a.example/1"})]})
    own = NS(by_pid={"P1": [(5, {"Owner [ref]": "https://a.example/1"})]})
    assert rd._db_refs(snap, own, "P1") == {
        "https://a.example/1": {"Status [ref]": [5, 6], "owners tab Owner [ref]": ["o5"]},
        "https://b.example/2": {"Status [ref]": [5]}}
    assert rd._db_refs(snap, None, "P9") == {}
