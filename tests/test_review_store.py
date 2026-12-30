"""Decisions (milestone 3): store.py, /api/decide, the two sidecars, concern linking (rivals and
self-resolution, never a lock), overlay, and the newest-snapshot default. Fixture staging dirs only,
never a real batch."""
import json
import shutil
import threading
import urllib.error
import urllib.request

import pytest

import review_data
import review_fixture
import server
import store

KEYS = ("key", "dir", "pid", "sheet_row", "ref_col", "kind", "decision", "suggested_value",
        "note", "reviewer", "ts", "undecided", "basis")      # basis: review_data.basis of the line as decided


@pytest.fixture
def scope(tmp_path):
    s = review_fixture.make_scope(tmp_path)
    data, _ = review_data.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    s["dataset"] = data
    s["dirs"] = store.dir_paths(data, tmp_path)
    return s


def line(data, pid, kind, col=None):
    for p in data["pipelines"]:
        if p["pid"] == pid:
            for l in p["lines"]:
                if l["kind"] == kind and (col is None or l["column"] == col):
                    return l
    raise AssertionError((pid, kind))


def item_key(data, kind):
    return next(i["key"] for p in data["pipelines"] for i in p["items"] if i["kind"] == kind)


def sidecars(s, l):
    d = s["dirs"][l["dir"]]
    return d / "review_log.jsonl", d / "review_decisions.json"


def logrecs(path):
    return [json.loads(x) for x in path.read_text().splitlines()]


def dec(s, recs, who="BL"):
    return store.decide(recs, s["dataset"], who, dirs=s["dirs"])


def test_decide_writes_both_sidecars_with_exact_shape(scope):
    l = line(scope["dataset"], "P9002", "fill")          # no contested column on P9002
    saved = dec(scope, [{"key": l["key"], "decision": "hold", "note": "wait"}])
    log, derived = sidecars(scope, l)
    recs = logrecs(log)
    assert recs == saved and len(recs) == 1
    r = recs[0]
    assert tuple(r) == KEYS
    assert (r["pid"], r["sheet_row"], r["ref_col"], r["kind"]) == ("P9002", l["sheet_row"], l["ref_col"], "fill")
    assert r["decision"] == "hold" and r["note"] == "wait" and r["suggested_value"] == ""
    assert r["reviewer"] == "BL" and r["undecided"] is False
    assert r["ts"][-6] in "+-" and r["ts"][-3] == ":"                      # ISO-8601 with a timezone offset
    d = json.loads(derived.read_text())
    assert set(d) == {"generated", "decisions"} and d["decisions"] == {l["key"]: r}


def test_a_person_is_recorded_by_initials_never_a_full_name(scope):
    l = line(scope["dataset"], "P9002", "fill")
    k = item_key(scope["dataset"], "concern")
    a = dec(scope, [{"key": l["key"], "decision": "hold"}], who="Baird Langenbrunner")
    b = store.record_items([{"key": k, "call": "dismissed"}], scope["dataset"],
                           "baird.langenbrunner@globalenergymonitor.org", dirs=scope["dirs"])
    assert [r["reviewer"] for r in a + b] == ["BL", "BL"]
    assert "Langenbrunner" not in "".join(p.read_text() for p in sidecars(scope, l))


def test_latest_wins_and_undo_unreviews(scope):
    l = line(scope["dataset"], "P9002", "fill")
    log, derived = sidecars(scope, l)
    dec(scope, [{"key": l["key"], "decision": "accept"}])
    dec(scope, [{"key": l["key"], "decision": "reject"}])
    assert json.loads(derived.read_text())["decisions"][l["key"]]["decision"] == "reject"
    store.overlay(scope["dataset"], scope["dirs"])
    assert (l["decision"], l["reviewed"], l["decided_by"]) == ("reject", True, "BL") and l["decided_at"]
    dec(scope, [{"key": l["key"], "undo": True}])
    recs = logrecs(log)
    assert len(recs) == 3 and recs[-1]["undecided"] is True          # appended, nothing deleted
    assert json.loads(derived.read_text())["decisions"][l["key"]]["undecided"] is True
    store.overlay(scope["dataset"], scope["dirs"])
    assert (l["decision"], l["reviewed"], l["decided_by"], l["decided_at"]) == (None, False, None, None)


def test_machine_reviewer_is_not_reviewed(scope):
    assert store.MACHINE_REVIEWERS == {"backend sync", "push", "apply_route_candidates"}
    l = line(scope["dataset"], "P9002", "fill")
    dec(scope, [{"key": l["key"], "decision": "accept"}], who="backend sync")
    assert not store.reviewed(store.latest(store.read_log(scope["dirs"][l["dir"]]))[l["key"]])
    store.overlay(scope["dataset"], scope["dirs"])
    assert l["reviewed"] is False and l["decision"] == "accept" and l["decided_by"] == "backend sync"
    assert l["applied"]["by"] == "backend sync" and l["applied"]["at"]
    dec(scope, [{"key": l["key"], "decision": "accept"}], who="BL")
    store.overlay(scope["dataset"], scope["dirs"])
    assert l["reviewed"] is True


def hourly_clock(monkeypatch, start="2026-10-01T18:00:00-04:00"):
    """Make each live call stamp one hour later than the last, from `start`. The log is replayed in time order (store.in_time_order), so a test that appends its own records between live calls has to give them timestamps that fall between, as a real push or sync would."""
    from datetime import datetime, timedelta
    import review_core.store as core
    t = [datetime.fromisoformat(start)]

    def tick():
        t[0] += timedelta(hours=1)
        return t[0].isoformat(timespec="seconds")
    monkeypatch.setattr(core, "now", tick)


def push_record(l, ts="2026-10-01T19:31:00-04:00"):
    return {"key": l["key"], "dir": l["dir"], "pid": "P9002", "sheet_row": l["sheet_row"], "ref_col": l["ref_col"],
            "kind": l["kind"], "decision": "accept", "suggested_value": "", "note": "written to the sheet",
            "reviewer": "push", "ts": ts, "undecided": False}


def test_a_push_record_after_an_accept_marks_it_applied_and_keeps_the_person_speaking(scope, monkeypatch):
    hourly_clock(monkeypatch)                                    # accept 19:00, push 19:31, reject 20:00, undo 21:00
    d, dirs = scope["dataset"], scope["dirs"]
    l = line(d, "P9002", "fill")
    dec(scope, [{"key": l["key"], "decision": "accept"}])
    store.append_records([push_record(l)], dirs)
    store.overlay(d, dirs)
    assert (l["decision"], l["reviewed"], l["decided_by"]) == ("accept", True, "BL")
    assert l["applied"] == {"by": "push", "at": "2026-10-01T19:31:00-04:00"}
    c = store.calls(store.read_log(dirs[l["dir"]]))[l["key"]]
    assert (c["person"]["reviewer"], c["machine"]["reviewer"], c["last"]["reviewer"]) == ("BL", "push", "push")
    # the person changes their mind after the push: the newer call speaks, the push stays as applied
    dec(scope, [{"key": l["key"], "decision": "reject", "note": "wrong figure"}])
    store.overlay(d, dirs)
    assert (l["decision"], l["decided_by"], l["applied"]["by"]) == ("reject", "BL", "push")
    # ... and an undo leaves the line undecided (not the push's accept) but still applied
    dec(scope, [{"key": l["key"], "undo": True}])
    store.overlay(d, dirs)
    assert (l["decision"], l["reviewed"], l["decided_by"], l["applied"]["by"]) == (None, False, None, "push")
    # a line nobody ever decided, with only a push record: the pre-fill shows (as a backend sync does)
    m = line(d, "P9001", "ref")
    store.append_records([dict(push_record(m), pid="P9001")], dirs)
    store.overlay(d, dirs)
    assert (m["decision"], m["reviewed"], m["decided_by"]) == ("accept", False, "push")


def test_legacy_single_column_fill_key_speaks_for_the_multi_column_line(scope):
    d, dirs = scope["dataset"], scope["dirs"]
    l = line(d, "P9002", "fill")
    multi = l["key"]                                                     # Capacity+CapacityUnits, as _fill_colid keys it today
    head, colid = multi.rsplit("|", 1)
    assert colid == "Capacity+CapacityUnits"
    legacy = head + "|Capacity"                                          # the pre-2026-10-01 key: first column only
    assert store.legacy_keys(multi) == [legacy, head + "|CapacityUnits"]
    assert store.legacy_keys(multi + "#FILL2") == [k + "#FILL2" for k in store.legacy_keys(multi)]
    assert store.legacy_keys(legacy) == [] and store.legacy_keys("nokey") == []
    store.append_records([dict(push_record(l), key=legacy, reviewer="BL"),                   # decided under the legacy key
                          dict(push_record(l), reviewer="backend sync", ts="2026-10-01T19:00:00-04:00")], dirs)  # a sync under the new key
    store.overlay(d, dirs)
    assert (l["decision"], l["reviewed"], l["decided_by"], l["applied"]["by"]) == ("accept", True, "BL", "backend sync")
    # a later person record under the new key, even an undo, ends the fallback
    store.append_records([dict(push_record(l, ts="2026-10-01T20:30:00-04:00"), reviewer="BL", undecided=True, decision=None)], dirs)
    store.overlay(d, dirs)
    assert (l["decision"], l["reviewed"]) == (None, False)


def test_rollback_restores_log_byte_for_byte(scope, monkeypatch):
    l = line(scope["dataset"], "P9002", "fill")
    log, derived = sidecars(scope, l)
    dec(scope, [{"key": l["key"], "decision": "accept"}])
    before_log, before_derived = log.read_bytes(), derived.read_bytes()

    def boom(path, text):
        raise OSError("disk full")
    monkeypatch.setattr(store, "atomic_write", boom)
    with pytest.raises(OSError):
        dec(scope, [{"key": l["key"], "decision": "hold"}])
    assert log.read_bytes() == before_log and derived.read_bytes() == before_derived
    # first-ever write failing leaves no log behind at all
    l2 = line(scope["dataset"], "P9001", "oo")
    log2, derived2 = sidecars(scope, l2)
    if not log2.exists():
        with pytest.raises(OSError):
            dec(scope, [{"key": l2["key"], "decision": "hold"}])
        assert not log2.exists() and not derived2.exists()


def test_validate_rejects_bad_requests(scope):
    d = scope["dataset"]
    l = line(d, "P9002", "fill")
    bad = [
        ([{"key": "nope::P1|1|x", "decision": "accept"}], "unknown key"),
        ([{"key": l["key"], "decision": "maybe"}], "decision"),
        ([{"key": l["key"]}], "no decision given"),                    # a bare key never defaults to accept
        ([{"key": l["key"], "decision": "suggest"}], "suggested_value or a note"),
        ([{"key": item_key(d, "unresolved"), "decision": "hold"}], "item"),
        ([], "non-empty"),
        (["x"], "not an object"),
    ]
    for recs, msg in bad:
        with pytest.raises(store.Invalid, match=msg):
            dec(scope, recs)
    assert not any((p / "review_log.jsonl").exists() for p in scope["dirs"].values())   # nothing written
    # a suggestion with a value, or with only a note, is accepted
    out = dec(scope, [{"key": l["key"], "decision": "suggest", "suggested_value": "9"}])
    assert out[0]["suggested_value"] == "9"
    out = dec(scope, [{"key": l["key"], "decision": "suggest", "note": "use the 2025 figure"}])
    assert out[0]["decision"] == "suggest"
    # one bad record refuses the whole request
    with pytest.raises(store.Invalid):
        dec(scope, [{"key": l["key"], "decision": "hold"}, {"key": "x", "decision": "hold"}])
    assert len(logrecs(sidecars(scope, l)[0])) == 2


def test_overlay_on_a_rebuilt_dataset(scope):
    l = line(scope["dataset"], "P9002", "fill")
    dec(scope, [{"key": l["key"], "decision": "accept"}])
    rebuilt, _ = review_data.build([scope["qc"], scope["deep"]], "Russia", "gas",
                                   data_dir=scope["data"], root=scope["root"])
    l2 = line(rebuilt, "P9002", "fill")
    assert (l2["decision"], l2["reviewed"]) == ("accept", True)
    assert l2["decided_by"] == "BL" and l2["decided_at"]
    other = line(rebuilt, "P9001", "ref")
    assert (other["decision"], other["reviewed"], other["decided_by"]) == (None, False, None)
    for p in rebuilt["pipelines"]:
        for i in p["items"]:
            assert i["reviewed"] is False and i["decided_by"] is None


def test_contested_line_is_decided_on_its_own(scope):
    d = scope["dataset"]
    l = line(d, "P9001", "ref", "Status")         # the P9001 concern contests Status with no candidate
    assert "rivals" not in l                       # a blank candidate is an inline note, never a rival
    for what in ("accept", "hold", "reject"):
        saved = dec(scope, [{"key": l["key"], "decision": what}])
        assert [r["decision"] for r in saved] == [what]            # no concern call rides along
    store.overlay(d, scope["dirs"])
    assert items_of(d, "concern")[0]["call"] is None               # the concern is still open, in the Items tab


@pytest.fixture
def live(scope, tmp_path):
    path = tmp_path / "review_data.json"
    path.write_text(json.dumps(scope["dataset"]), encoding="utf-8")
    app = server.App(path, "TR", batches_root=scope["root"])
    httpd = server.make_server(app, "127.0.0.1", 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}", scope
    httpd.shutdown()
    httpd.server_close()


def post(url, body):
    req = urllib.request.Request(url, data=body if isinstance(body, bytes) else json.dumps(body).encode(),
                                 method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def get_json(url):
    with urllib.request.urlopen(url) as r:
        return json.loads(r.read())


def test_api_decide_roundtrip_undo_and_server_side_stamps(live):
    base, s = live
    l = line(s["dataset"], "P9002", "fill")
    # the client cannot choose reviewer or ts
    st, body = post(base + "/api/decide", [{"key": l["key"], "decision": "accept",
                                            "reviewer": "someone else", "ts": "1999-01-01"}])
    assert st == 200
    r = body["saved"][0]
    assert r["reviewer"] == "TR" and r["ts"].startswith("20")
    data = get_json(base + "/api/data")                      # reload shows the decision
    got = line(data, "P9002", "fill")
    assert (got["decision"], got["reviewed"], got["decided_by"]) == ("accept", True, "TR")
    assert get_json(base + "/api/decisions?dir=" + l["dir"])["decisions"][l["key"]] == r
    st, body = post(base + "/api/decide", [{"key": l["key"], "undo": True}])
    assert st == 200 and body["saved"][0]["undecided"] is True
    assert line(get_json(base + "/api/data"), "P9002", "fill")["reviewed"] is False


def test_api_decide_accepts_a_contested_line(live):
    base, s = live
    l = line(s["dataset"], "P9001", "ref", "Status")
    st, body = post(base + "/api/decide", [{"key": l["key"], "decision": "accept"}])
    assert st == 200 and len(body["saved"]) == 1 and "rival" not in body["saved"][0]
    got = next(i for p in get_json(base + "/api/data")["pipelines"] for i in p["items"] if i["kind"] == "concern")
    assert got["call"] is None


def test_api_decide_bad_requests_are_400_and_write_nothing(live):
    base, s = live
    l = line(s["dataset"], "P9002", "fill")
    for body in ([{"key": "nope", "decision": "accept"}], [{"key": l["key"], "decision": "x"}],
                 [{"key": l["key"], "decision": "suggest"}], {"not": "a list"}, b"not json"):
        st, _ = post(base + "/api/decide", body)
        assert st == 400, body
    assert not any((p / "review_log.jsonl").exists() for p in s["dirs"].values())
    assert get_json(base + "/api/decisions?dir=" + l["dir"]) == {"dir": l["dir"], "decisions": {}}
    with pytest.raises(urllib.error.HTTPError) as e:
        get_json(base + "/api/decisions?dir=batches/elsewhere")
    assert e.value.code == 404


def test_snapshot_default_is_newest_and_recorded_is_kept(tmp_path):
    s = review_fixture.make_scope(tmp_path)
    shutil.copy(s["data"] / review_fixture.SNAP_NAME, s["data"] / "GGIT_gas_snapshot_21000101.csv")
    data, _ = review_data.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    assert data["scope"]["snapshot"] == "GGIT_gas_snapshot_21000101.csv"
    assert data["scope"]["recorded_snapshot"] == review_fixture.SNAP_NAME
    # --snapshot still overrides
    old = s["data"] / review_fixture.SNAP_NAME
    data, _ = review_data.build([s["qc"], s["deep"]], "Russia", "gas", snapshot=old,
                                data_dir=s["data"], root=s["root"])
    assert data["scope"]["snapshot"] == review_fixture.SNAP_NAME
    assert data["scope"]["recorded_snapshot"] == review_fixture.SNAP_NAME


# ---- milestone 4: items, bulk, backend sync ----------------------------------------

ITEM_KEYS = ("key", "dir", "pid", "kind", "call", "note", "reviewer", "ts", "undecided")


def items_of(data, kind):
    return [i for p in data["pipelines"] for i in p["items"] if i["kind"] == kind]


def call(s, recs, who="BL"):
    return store.record_items(recs, s["dataset"], who, dirs=s["dirs"])


def test_item_call_writes_same_sidecars_with_item_shape(scope):
    it = next(i for i in items_of(scope["dataset"], "routeqc") if i["dir"].endswith("deepsweep-x"))
    log, derived = sidecars(scope, it)
    saved = call(scope, [{"key": it["key"], "call": "todo", "note": "check the route"}])
    recs = logrecs(log)
    assert recs == saved and tuple(recs[0]) == ITEM_KEYS
    assert (recs[0]["pid"], recs[0]["kind"], recs[0]["call"], recs[0]["undecided"]) == (next(p["pid"] for p in scope["dataset"]["pipelines"] if it in p["items"]), "routeqc", "todo", False)
    # a line decision in the same dir lands in the same file, keyed separately
    l = next(l for p in scope["dataset"]["pipelines"] for l in p["lines"]
             if l["dir"] == it["dir"] and not l["in_backend"])
    dec(scope, [{"key": l["key"], "decision": "hold"}])
    assert len(logrecs(log)) == 2
    d = json.loads(derived.read_text())["decisions"]
    assert d[it["key"]]["call"] == "todo" and d[l["key"]]["decision"] == "hold"
    store.overlay(scope["dataset"], scope["dirs"])
    assert (it["call"], it["call_note"], it["reviewed"], it["decided_by"]) == ("todo", "check the route", True, "BL")
    assert it["decided_at"]


def test_item_vocabulary_per_kind_enforced(scope):
    d = scope["dataset"]
    assert store.ITEM_CALLS["concern"] == ("confirmed", "dismissed", "needs_research")
    assert store.ITEM_CALLS["dedupe"] == ("accept", "hold", "reject")
    for k in store.ITEM_KINDS:
        if k not in ("concern", "dedupe"):
            assert store.ITEM_CALLS[k] == ("noted", "todo", "dismissed")
    assert "wikidiff" not in store.ITEM_KINDS       # sheet-vs-wiki diffs left the app 2026-10-02
    concern, rqc = items_of(d, "concern")[0], items_of(d, "routeqc")[0]
    for bad in ({"key": concern["key"], "call": "noted"}, {"key": rqc["key"], "call": "confirmed"},
                {"key": rqc["key"], "call": ""}, {"key": rqc["key"]}):
        with pytest.raises(store.Invalid, match="call"):
            call(scope, [bad])
    with pytest.raises(store.Invalid, match="is a line"):
        call(scope, [{"key": line(d, "P9002", "fill")["key"], "call": "noted"}])
    with pytest.raises(store.Invalid, match="unknown key"):
        call(scope, [{"key": "nope", "call": "noted"}])
    with pytest.raises(store.Invalid):
        call(scope, [])
    assert not any((p / "review_log.jsonl").exists() for p in scope["dirs"].values())
    for c in store.ITEM_CALLS["concern"]:
        assert call(scope, [{"key": concern["key"], "call": c}])[0]["call"] == c


def test_a_concern_call_and_a_line_call_are_independent(scope):
    d = scope["dataset"]
    l = line(d, "P9001", "ref", "Status")
    concern = items_of(d, "concern")[0]
    call(scope, [{"key": concern["key"], "call": "dismissed"}])
    store.overlay(d, scope["dirs"])                       # what server.App does before validating
    assert concern["call"] == "dismissed"
    assert dec(scope, [{"key": l["key"], "decision": "accept"}])[0]["decision"] == "accept"
    call(scope, [{"key": concern["key"], "undo": True}])
    store.overlay(d, scope["dirs"])
    assert concern["call"] is None and l["decision"] == "accept"      # neither call moved the other


def test_item_undo(scope):
    it = items_of(scope["dataset"], "flag")[0]
    log, derived = sidecars(scope, it)
    call(scope, [{"key": it["key"], "call": "noted"}])
    out = call(scope, [{"key": it["key"], "undo": True}])
    assert out[0]["undecided"] is True and out[0]["call"] == "" and len(logrecs(log)) == 2
    assert json.loads(derived.read_text())["decisions"][it["key"]]["undecided"] is True
    store.overlay(scope["dataset"], scope["dirs"])
    assert (it["call"], it["reviewed"], it["decided_by"], it["decided_at"]) == (None, False, None, None)


def test_item_write_failure_rolls_back(scope, monkeypatch):
    it = items_of(scope["dataset"], "flag")[0]
    log, _ = sidecars(scope, it)
    monkeypatch.setattr(store, "atomic_write", lambda p, t: (_ for _ in ()).throw(OSError("full")))
    with pytest.raises(OSError):
        call(scope, [{"key": it["key"], "call": "noted"}])
    assert not log.exists()


def test_bulk_with_a_contested_line_saves_both(scope):
    d = scope["dataset"]
    ok = line(d, "P9002", "fill")
    contested = line(d, "P9001", "ref", "Status")
    out = dec(scope, [{"key": ok["key"], "decision": "accept"}, {"key": contested["key"], "decision": "accept"}])
    assert [r["decision"] for r in out] == ["accept", "accept"]


def test_sync_backend_stamps_machine_records_only_where_no_person_decided(scope):
    d = scope["dataset"]
    held = line(d, "P9005", "fill")                 # in_backend in the fixture snapshot
    assert held["in_backend"]
    person = line(d, "P9002", "fill")
    person["in_backend"] = True                     # pretend the refresh now holds it too
    dec(scope, [{"key": person["key"], "decision": "reject"}])
    store.overlay(d, scope["dirs"])
    out = store.sync_backend(d, scope["dirs"], "GGIT_gas_snapshot_X.csv")
    assert {r["key"] for r in out} == {l["key"] for p in d["pipelines"] for l in p["lines"]
                                         if l["in_backend"] and l["key"] != person["key"]}
    assert all(r["reviewer"] == "backend sync" and r["decision"] == "accept" and not r["undecided"]
               and r["note"] == "already in backend after refresh GGIT_gas_snapshot_X.csv" for r in out)
    store.overlay(d, scope["dirs"])
    assert (held["decision"], held["reviewed"], held["decided_by"]) == ("accept", False, "backend sync")
    assert (person["decision"], person["decided_by"]) == ("reject", "BL")      # a person's call is never touched
    assert store.sync_backend(d, scope["dirs"], "x") == []                        # idempotent
    dec(scope, [{"key": held["key"], "decision": "hold"}])                        # a person can still override
    store.overlay(d, scope["dirs"])
    assert (held["decision"], held["reviewed"]) == ("hold", True)


def test_api_item_roundtrip_and_errors(live):
    base, s = live
    it = items_of(s["dataset"], "unresolved")[0]
    st, body = post(base + "/api/item", [{"key": it["key"], "call": "dismissed", "note": "n/a",
                                          "reviewer": "someone else"}])
    assert st == 200 and body["saved"][0]["reviewer"] == "TR" and body["saved"][0]["call"] == "dismissed"
    got = next(i for p in get_json(base + "/api/data")["pipelines"] for i in p["items"] if i["key"] == it["key"])
    assert (got["call"], got["call_note"], got["reviewed"], got["decided_by"]) == ("dismissed", "n/a", True, "TR")
    st, body = post(base + "/api/item", [{"key": it["key"], "undo": True}])
    assert st == 200 and body["saved"][0]["undecided"] is True
    for bad in ([{"key": it["key"], "call": "confirmed"}], [{"key": "nope", "call": "noted"}],
                [{"key": line(s["dataset"], "P9002", "fill")["key"], "call": "noted"}], {"x": 1}, b"not json"):
        assert post(base + "/api/item", bad)[0] == 400, bad


def test_api_bulk_decide_with_a_contested_line_saves_all(live):
    base, s = live
    ok = line(s["dataset"], "P9002", "fill")
    contested = line(s["dataset"], "P9001", "ref", "Status")
    st, body = post(base + "/api/decide", [{"key": ok["key"], "decision": "accept"},
                                           {"key": contested["key"], "decision": "accept"}])
    assert st == 200 and len(body["saved"]) == 2


# ---- /api/refresh with a stubbed pull ----------------------------------------------

NEWER = "GGIT_gas_snapshot_21000101.csv"


def _stub(tmp_path, data_dir, body):
    """A refresh command that 'pulls' a newer snapshot: copies a prepared CSV into the data dir."""
    sh = tmp_path / "fake_refresh.sh"
    sh.write_text(body.replace("{data}", str(data_dir)).replace("{src}", str(tmp_path / "newer.csv")))
    sh.chmod(0o755)
    return [str(sh)]


def _newer_csv(s):
    """The fixture snapshot with P9002's proposed Capacity fill now on the sheet (row 5)."""
    import csv
    src = s["data"] / review_fixture.SNAP_NAME
    rows = list(csv.reader(open(src, encoding="utf-8", newline="")))
    h = rows[2]
    for r in rows[3:]:
        if r[h.index("ProjectID")] == "P9002":
            r[h.index("Capacity")], r[h.index("CapacityUnits")] = "7.5", "bcm/y"
            r[h.index("Capacity [ref]")] = "http://new.example/b"
    out = s["tmp"] / "newer.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(rows)


def built_app(s, tmp_path, cmd):
    path = tmp_path / "review_data.json"
    argv = ["--country", "Russia", "--commodity", "gas", "--dirs", str(s["qc"]), str(s["deep"]),
            "--batches-root", str(s["root"]), "--data-dir", str(s["data"]), "--out", str(path)]
    review_data.main(argv)
    return server.App(path, "TR", batches_root=s["root"], build_argv=argv, refresh_cmd=cmd)


def serve(app):
    httpd = server.make_server(app, "127.0.0.1", 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


def test_refresh_rebuilds_and_backend_syncs(tmp_path):
    s = review_fixture.make_scope(tmp_path)
    _newer_csv(s)
    app = built_app(s, tmp_path, _stub(tmp_path, s["data"], '#!/bin/sh\ncp "{src}" "{data}/' + NEWER + '"\n'))
    httpd, base = serve(app)
    try:
        assert get_json(base + "/api/whoami")["caps"]["refresh"] is True
        before = get_json(base + "/api/data")
        fill = line(before, "P9002", "fill")
        assert fill["in_backend"] is False and before["scope"]["snapshot"] == review_fixture.SNAP_NAME
        st, body = post(base + "/api/refresh", b"{}")
        assert st == 200, body
        assert body["snapshot"] == NEWER and body["synced"] >= 1 and body["lines"] == sum(len(p["lines"]) for p in before["pipelines"])
        after = get_json(base + "/api/data")
        fill = line(after, "P9002", "fill")
        assert fill["in_backend"] is True
        assert (fill["decision"], fill["decided_by"], fill["reviewed"]) == ("accept", "backend sync", False)
        log = logrecs(store.dir_paths(after, tmp_path)[fill["dir"]] / "review_log.jsonl")
        mine = [r for r in log if r["key"] == fill["key"]]
        assert mine and mine[-1]["reviewer"] == "backend sync" and mine[-1]["note"] == f"already in backend after refresh {NEWER}"
        # a second refresh stamps nothing new
        assert post(base + "/api/refresh", b"{}")[1]["synced"] == 0
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_refresh_failure_and_no_build(tmp_path):
    s = review_fixture.make_scope(tmp_path)
    app = built_app(s, tmp_path, _stub(tmp_path, s["data"], "#!/bin/sh\necho 'auth expired' >&2\nexit 3\n"))
    httpd, base = serve(app)
    try:
        st, body = post(base + "/api/refresh", b"{}")
        assert st == 502 and "auth expired" in body["error"]
        assert not any((p / "review_log.jsonl").exists() for p in (s["deep"], s["qc"]))
    finally:
        httpd.shutdown()
        httpd.server_close()
    nb = server.App(tmp_path / "review_data.json", "TR", batches_root=s["root"])
    assert nb.whoami()["caps"]["refresh"] is False
    with pytest.raises(server.Refusal) as e:
        nb.refresh()
    assert e.value.status == 409


# ---- milestone 5: suggest --------------------------------------------------------------

def test_api_suggest_roundtrip_counts_as_reviewed_and_undoes(live):
    base, s = live
    l = line(s["dataset"], "P9002", "fill")
    st, body = post(base + "/api/decide", [{"key": l["key"], "decision": "suggest",
                                            "suggested_value": "8.25", "note": "2025 annual report"}])
    assert st == 200
    r = body["saved"][0]
    assert (r["decision"], r["suggested_value"], r["note"], r["undecided"]) == ("suggest", "8.25", "2025 annual report", False)
    assert r["reviewer"] and r["ts"] and set(KEYS) <= set(r)
    # on reload the line carries the suggestion and is reviewed (a person's call)
    got = line(get_json(base + "/api/data"), "P9002", "fill")
    assert (got["decision"], got["reviewed"], got["suggested_value"], got["decision_note"]) == \
        ("suggest", True, "8.25", "2025 annual report")
    assert store.reviewed(r)
    # a note-only suggestion is valid; a bare one is a 400
    assert post(base + "/api/decide", [{"key": l["key"], "decision": "suggest", "note": "look again"}])[0] == 200
    assert post(base + "/api/decide", [{"key": l["key"], "decision": "suggest"}])[0] == 400
    # undo takes it back
    assert post(base + "/api/decide", [{"key": l["key"], "undo": True}])[0] == 200
    assert line(get_json(base + "/api/data"), "P9002", "fill")["reviewed"] is False


# ---- concerns answered from the line: self-resolution (milestone 6) + rivals (2026-10-01) ----

def p9001_concern(data, contested):
    """Set the P9001 concern's candidates and re-link rivals (review_data does it at build time)."""
    c = next(i for i in next(p for p in data["pipelines"] if p["pid"] == "P9001")["items"]
             if i["kind"] == "concern")
    c["contested"] = contested
    review_fixture.relink(data)
    return c


def test_accepting_a_value_never_closes_an_identity_concern(scope):
    d = scope["dataset"]
    status = line(d, "P9001", "ref", "Status")
    c = p9001_concern(d, {"Status": "operating"})
    assert store.resolves(status, c) == ["Status"]
    for kind in ("duplicate", "existence", "existence/duplicate", "line_identity"):
        c["concern_type"] = kind
        assert store.resolves(status, c) == [], kind


def test_resolves_equality_rule_and_empty_never_matches(scope):
    d = scope["dataset"]
    status, owner = line(d, "P9001", "ref", "Status"), line(d, "P9001", "oo")
    c = p9001_concern(d, {"Status": " operating ", "Owner1": "OldCo"})
    assert store.resolves(status, c) == ["Status"] and store.rival_of(status, c["key"]) is None
    assert status["rivals"] == [dict(status["rivals"][0], cols={}, agrees=["Status"], value="")]
    rv = store.rival_of(owner, c["key"])                             # proposed NewCo != candidate OldCo
    assert (rv["cols"], rv["value"], rv["agrees"], rv["concern_type"]) == ({"Owner1": "OldCo"}, "OldCo", [], "attribution")
    assert c["rival_lines"] == [status["key"], owner["key"]]
    c = p9001_concern(d, {"Status": "suspended"})                    # (b) a differing value is a rival
    assert store.resolves(status, c) == [] and store.rival_of(status, c["key"])["cols"] == {"Status": "suspended"}
    c = p9001_concern(d, {"Status": ""})                             # (c) empty = unsourced: no rival, no match
    assert store.resolves(status, c) == [] and "rivals" not in status and "rival_lines" not in c
    status["proposed_values"] = {"Status": ""}
    c["contested"] = {"Status": "operating"}
    assert store.resolves(status, c) == []                           # a proposed blank never matches


def test_proposed_on_reads_values_then_a_status_line(scope):
    d = scope["dataset"]
    st = line(d, "P9002", "status")
    assert store.proposed_on(st, "Status") == "construction" and store.proposed_on(st, "Capacity") == ""
    assert store.proposed_on(line(d, "P9002", "fill"), "Capacity") == "7.5"


def test_accepting_the_resolving_line_dismisses_the_concern_and_the_rest_decide_freely(scope):
    d = scope["dataset"]
    status, owner = line(d, "P9001", "ref", "Status"), line(d, "P9001", "oo")
    c = p9001_concern(d, {"Status": "operating", "Owner1": "OldCo"})
    assert len(dec(scope, [{"key": owner["key"], "decision": "accept"}])) == 1   # a rival never blocks; no call either
    saved = dec(scope, [{"key": status["key"], "decision": "accept"}])
    assert [r["key"] for r in saved] == [status["key"], c["key"]]
    item = saved[1]
    assert (item["kind"], item["call"], item["note"], item["reviewer"], item["undecided"]) == \
        ("concern", "dismissed", "resolved by accepted Status fill", "BL", False)
    assert set(item) == {"key", "dir", "pid", "kind", "call", "note", "reviewer", "ts", "undecided"}
    assert logrecs(sidecars(scope, status)[0])[-1] == item
    store.overlay(d, scope["dirs"])
    # (d) a concern with a live call is not dismissed again
    assert len(dec(scope, [{"key": status["key"], "decision": "accept"}])) == 1


def test_accept_candidate_records_a_suggest_and_confirms_the_concern(scope):
    d = scope["dataset"]
    owner = line(d, "P9001", "oo")
    c = p9001_concern(d, {"Status": "operating", "Owner1": "OldCo"})
    saved = dec(scope, [{"key": owner["key"], "rival": c["key"]}])          # decision defaults to suggest
    assert [r["key"] for r in saved] == [owner["key"], c["key"]]
    rec, item = saved
    assert (rec["decision"], rec["suggested_value"], rec["rival"], rec["note"]) == ("suggest", "OldCo", c["key"], "")
    assert set(rec) == set(KEYS) | {"rival"}
    assert (item["call"], item["note"], item["reviewer"]) == ("confirmed", "candidate accepted on Owner1", "BL")
    store.overlay(d, scope["dirs"])
    assert (owner["decision"], owner["suggested_value"], owner["rival"]) == ("suggest", "OldCo", c["key"])
    assert c["call"] == "confirmed"
    # pressing it again on a confirmed concern writes the line only; a note or value of one's own rides along
    saved = dec(scope, [{"key": owner["key"], "rival": c["key"], "decision": "suggest", "note": "per the register"}])
    assert len(saved) == 1 and saved[0]["note"] == "per the register" and saved[0]["suggested_value"] == "OldCo"
    # undo drops the rival with the decision; the concern stays confirmed (undo its call by hand)
    dec(scope, [{"key": owner["key"], "undo": True}])
    store.overlay(d, scope["dirs"])
    assert owner["rival"] is None and owner["decision"] is None and c["call"] == "confirmed"


def test_rival_requests_refused_when_no_candidate_or_another_decision(scope):
    d = scope["dataset"]
    status, owner, fill = line(d, "P9001", "ref", "Status"), line(d, "P9001", "oo"), line(d, "P9002", "fill")
    c = p9001_concern(d, {"Status": "operating", "Owner1": "OldCo"})
    for bad, why in (([{"key": status["key"], "rival": c["key"]}], "not a concern with a candidate"),   # it agrees
                     ([{"key": fill["key"], "rival": c["key"]}], "not a concern with a candidate"),     # another pipeline
                     ([{"key": owner["key"], "rival": "nope"}], "not a concern with a candidate"),
                     ([{"key": owner["key"], "rival": c["key"], "decision": "accept"}], "recorded as suggest")):
        with pytest.raises(store.Invalid, match=why):
            dec(scope, bad)
    assert not any((p / "review_log.jsonl").exists() for p in scope["dirs"].values())


def test_confirmed_wins_over_dismissed_for_one_concern_in_one_request(scope):
    d = scope["dataset"]
    status, owner = line(d, "P9001", "ref", "Status"), line(d, "P9001", "oo")
    c = p9001_concern(d, {"Status": "operating", "Owner1": "OldCo"})
    saved = dec(scope, [{"key": status["key"], "decision": "accept"}, {"key": owner["key"], "rival": c["key"]}])
    assert [r.get("call") for r in saved] == [None, None, "confirmed"] and saved[2]["key"] == c["key"]
    saved = dec(scope, [{"key": owner["key"], "rival": c["key"]}, {"key": status["key"], "decision": "accept"}],
                who="AB")
    assert [r.get("call") for r in saved] == [None, None, "confirmed"]     # order does not matter


def test_rival_value_joins_several_columns(scope):
    assert review_data.rival_value({"Capacity": "7"}) == "7"
    assert review_data.rival_value({"Capacity": "7", "CapacityUnits": "bcm/y"}) == "Capacity=7; CapacityUnits=bcm/y"
    d = scope["dataset"]
    fill = line(d, "P9002", "fill")
    c = next(i for p in d["pipelines"] if p["pid"] == "P9002" for i in p["items"] if i["kind"] == "flag")
    c["kind"], c["contested"] = "concern", {"Capacity": "8", "CapacityUnits": "bcm/y"}     # agrees on units only
    review_fixture.relink(d)
    rv = store.rival_of(fill, c["key"])
    assert (rv["cols"], rv["agrees"], rv["value"]) == ({"Capacity": "8"}, ["CapacityUnits"], "8")


def test_undo_and_hold_do_not_dismiss_and_undo_does_not_reopen(scope):
    d = scope["dataset"]
    status = line(d, "P9001", "ref", "Status")
    c = p9001_concern(d, {"Status": "operating"})
    assert len(dec(scope, [{"key": status["key"], "decision": "hold"}])) == 1
    assert len(dec(scope, [{"key": status["key"], "decision": "accept"}])) == 2
    dec(scope, [{"key": status["key"], "undo": True}])
    store.overlay(d, scope["dirs"])
    assert next(i for p in d["pipelines"] for i in p["items"] if i["key"] == c["key"])["call"] == "dismissed"


def test_machine_reviewer_accept_does_not_dismiss(scope):
    d = scope["dataset"]
    status = line(d, "P9001", "ref", "Status")
    p9001_concern(d, {"Status": "operating"})
    saved = dec(scope, [{"key": status["key"], "decision": "accept"}], who=store.SYNC_REVIEWER)
    assert len(saved) == 1


def test_bulk_with_a_self_resolving_line_and_two_lines_one_dismissal(scope):
    d = scope["dataset"]
    status, fill = line(d, "P9001", "ref", "Status"), line(d, "P9002", "fill")
    c = p9001_concern(d, {"Status": "operating"})
    saved = dec(scope, [{"key": status["key"], "decision": "accept"}, {"key": fill["key"], "decision": "accept"}])
    assert [r.get("call") for r in saved] == [None, None, "dismissed"] and saved[2]["key"] == c["key"]


def _serve(scope, tmp_path):
    path = tmp_path / "review_data.json"
    path.write_text(json.dumps(scope["dataset"]), encoding="utf-8")
    httpd = server.make_server(server.App(path, "TR", batches_root=scope["root"]), "127.0.0.1", 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}", scope
    httpd.shutdown()
    httpd.server_close()


def test_api_accept_self_resolving_line_returns_item_record(scope, tmp_path):
    p9001_concern(scope["dataset"], {"Status": "operating", "Owner1": "OldCo"})
    base, s = next(_serve(scope, tmp_path))
    status, owner = line(s["dataset"], "P9001", "ref", "Status"), line(s["dataset"], "P9001", "oo")
    st, body = post(base + "/api/decide", [{"key": status["key"], "decision": "accept"}])
    assert st == 200 and [("call" in r) for r in body["saved"]] == [False, True]
    assert body["saved"][1]["call"] == "dismissed" and body["saved"][1]["reviewer"] == "TR"
    assert post(base + "/api/decide", [{"key": owner["key"], "decision": "accept"}])[0] == 200
    got = next(i for p in get_json(base + "/api/data")["pipelines"] for i in p["items"] if i["kind"] == "concern")
    assert got["call"] == "dismissed" and got["call_note"] == "resolved by accepted Status fill"


def test_api_accept_candidate_roundtrip_and_refusals(scope, tmp_path):
    c = p9001_concern(scope["dataset"], {"Status": "operating", "Owner1": "OldCo"})
    base, s = next(_serve(scope, tmp_path))
    owner = line(s["dataset"], "P9001", "oo")
    assert post(base + "/api/decide", [{"key": owner["key"], "rival": c["key"], "decision": "accept"}])[0] == 400
    assert post(base + "/api/decide", [{"key": owner["key"], "rival": "nope"}])[0] == 400
    st, body = post(base + "/api/decide", [{"key": owner["key"], "rival": c["key"]}])
    assert st == 200 and [r.get("call") for r in body["saved"]] == [None, "confirmed"]
    assert (body["saved"][0]["decision"], body["saved"][0]["suggested_value"], body["saved"][0]["rival"]) == ("suggest", "OldCo", c["key"])
    data = get_json(base + "/api/data")
    got = line(data, "P9001", "oo")
    assert (got["decision"], got["suggested_value"], got["rival"]) == ("suggest", "OldCo", c["key"])
    assert next(i for p in data["pipelines"] for i in p["items"] if i["kind"] == "concern")["call"] == "confirmed"


# ---- a status line covers the Status [ref] record folded into it: one call, both records ----

@pytest.fixture
def covered(tmp_path):
    from review_fixture import _rec
    s = review_fixture.make_scope(tmp_path)
    f = s["deep"] / "staged_resolutions.json"
    doc = json.loads(f.read_text())
    doc["resolutions"].append(_rec(
        "P9002", 5, "Status [ref]", "FILL", "REFS_ADDED", value_cols=["Status"], primary_value_col="Status",
        values={"Status": "construction"}, proposed_refs=["http://third.example/c"], tier="medium"))
    f.write_text(json.dumps(doc))
    data, _ = review_data.build([s["qc"], s["deep"]], "Russia", "gas", data_dir=s["data"], root=s["root"])
    s["dataset"], s["dirs"] = data, store.dir_paths(data, tmp_path)
    return s


def test_deciding_a_status_line_writes_the_covered_record_too(covered):
    d = covered["dataset"]
    st = line(d, "P9002", "status")
    (c,) = st["covers"]
    saved = dec(covered, [{"key": st["key"], "decision": "accept"}])
    assert [r["key"] for r in saved] == [st["key"], c["key"]]
    mine, cov = saved
    assert tuple(mine) == KEYS and tuple(cov) == KEYS + ("via",)
    assert mine["basis"] == st["basis"] and len(mine["basis"]) == 12
    assert (cov["via"], cov["kind"], cov["ref_col"], cov["decision"], cov["reviewer"], cov["ts"]) == \
        (st["key"], "fill", "Status [ref]", "accept", "BL", mine["ts"])
    derived = json.loads(sidecars(covered, st)[1].read_text())["decisions"]
    assert derived[st["key"]]["decision"] == derived[c["key"]]["decision"] == "accept"
    store.overlay(d, covered["dirs"])
    assert (c["decision"], c["decided_by"], st["uncovered"]) == ("accept", "BL", [])
    # the consumer-side reader sees a person's accept on BOTH staged records
    import decisions
    dx = decisions.Decisions(covered["dirs"][st["dir"]])
    recs = json.loads((covered["deep"] / "staged_resolutions.json").read_text())["resolutions"]
    both = [r for r in recs if r["project_id"] == "P9002" and r["primary_value_col"] == "Status"]
    assert len(both) == 2 and all(dx.for_record(r)["decision"] == "accept" for r in both)
    # undo fans out the same way
    out = dec(covered, [{"key": st["key"], "undo": True}])
    assert [r["undecided"] for r in out] == [True, True]
    store.overlay(d, covered["dirs"])
    assert (st["decision"], c["decision"], st["uncovered"]) == (None, None, [])


def test_a_call_made_before_the_fold_shows_as_uncovered_until_repeated(covered):
    d = covered["dataset"]
    st = line(d, "P9002", "status")
    (c,) = st["covers"]
    # the record as it was written before the fold existed: the status key only
    store._write([{"key": st["key"], "dir": st["dir"], "pid": "P9002", "sheet_row": 5, "ref_col": "__STATUS__",
                   "kind": "status", "decision": "accept", "suggested_value": "", "note": "",
                   "reviewer": "BL", "ts": None, "undecided": False}], covered["dirs"])
    store.overlay(d, covered["dirs"])
    assert st["decision"] == "accept" and c["decision"] is None and st["uncovered"] == [c["key"]]
    dec(covered, [{"key": st["key"], "decision": "accept"}])
    store.overlay(d, covered["dirs"])
    assert st["uncovered"] == [] and c["decision"] == "accept"


def test_sync_backend_covers_the_folded_record(covered):
    d = covered["dataset"]
    st = line(d, "P9002", "status")
    st["in_backend"] = True
    out = store.sync_backend(d, covered["dirs"], "X.csv")
    keys = [r["key"] for r in out]
    assert st["key"] in keys and st["covers"][0]["key"] in keys
    assert all(r["reviewer"] == "backend sync" for r in out)
    assert store.sync_backend(d, covered["dirs"], "X.csv") == []
