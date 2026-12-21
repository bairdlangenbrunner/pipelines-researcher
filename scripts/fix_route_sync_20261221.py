"""One-off route-sync repair on the Oil/NGL tab (Baird 2026-12-21: "fix it all"). Plan by default, --apply writes.
usage: python scripts/fix_route_sync_20261221.py [--apply]

P7274 Longhorn refined products: the sheet says Mapped / high, but its routes-repo file has no geometry (never had any;
the 2025-01 note says a route was added for all segments, and it never reached the repo). Set back to Not mapped + no route.
P0095 Longhorn crude: its only geometry is two straight lines (Crane to Houston, Crane to Midland area), rated high.
Re-grade to very low (straight line/schematic).
Protocol: FORMULA read first (abort on a formula), ProjectID match, before/after backup CSV in notes/, RAW cell-scoped
writes, RouteNotes appended (never replaced), Researcher=CB + LastUpdated=today, readback verify."""
import csv, json, sys, os
from datetime import date, datetime
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__))
from apply_route_candidates import SHEET_ID, a1, gws, batch_get

T = "Oil/NGL pipelines"
NOT_MAPPED = "Not mapped (but could be — route or endpoints are known)"
PLAN = {
    "P7274": ({"RouteType": NOT_MAPPED, "RouteAccuracy": "no route"},
              "CB 2026-12-21: set back to not mapped. The routes repo file for this row holds no geometry, and the route "
              "this note mentions never reached the repo. The Longhorn system map in Route [ref] can be traced."),
    "P0095": ({"RouteAccuracy": "very low (straight line/schematic)"},
              "CB 2026-12-21: accuracy set to very low. The route in the routes repo is two straight lines, not a traced route."),
}
apply = "--apply" in sys.argv
body = gws("gws-gem", "get", "--params", json.dumps({"spreadsheetId": SHEET_ID, "range": f"'{T}'",
           "valueRenderOption": "FORMULA", "majorDimension": "ROWS"}))
rows = body["values"]; h = rows[2]; col = {c: i for i, c in reversed(list(enumerate(h)))}
def cell(r, c): return rows[r - 1][c] if len(rows[r - 1]) > c else ""
serial = (datetime.now(ZoneInfo("America/New_York")).date() - date(1899, 12, 30)).days
data, backup = [], []
for pid, (vals, note) in PLAN.items():
    hits = [i + 1 for i, r in enumerate(rows) if i > 2 and len(r) > col["ProjectID"] and r[col["ProjectID"]] == pid]
    assert len(hits) == 1, f"{pid}: {len(hits)} rows"
    r = hits[0]
    cur_notes = str(cell(r, col["RouteNotes"])).strip()
    writes = dict(vals, RouteNotes=(cur_notes + " " + note).strip() if note not in cur_notes else cur_notes,
                  Researcher="CB", LastUpdated=serial)
    for name, v in writes.items():
        before = cell(r, col[name])
        assert not str(before).startswith("="), f"formula in {name} row {r}"
        if before == v:
            continue
        data.append({"range": f"'{T}'!{a1(col[name])}{r}", "values": [[v]]})
        backup.append([pid, r, name, before, v])
for b in backup:
    print(*b, sep=" | ")
if not apply:
    sys.exit(f"{len(data)} cells planned; re-run with --apply")
out = f"notes/sheet-write-2026-12-21-route-sync-longhorn.csv"
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["pid", "row", "column", "before", "after"]); w.writerows(backup)
resp = gws("gws-gem-write", "batchUpdate", "--params", json.dumps({"spreadsheetId": SHEET_ID}),
           "--json", json.dumps({"valueInputOption": "RAW", "data": data}))
print("wrote", resp.get("totalUpdatedCells"), "cells; backup", out)
got = batch_get(T, [d["range"].split("!")[1] for d in data], "UNFORMATTED_VALUE")
bad = [(d["range"], d["values"][0][0], g) for d, g in zip(data, got) if (g[0][0] if g and g[0] else None) != d["values"][0][0]]
print("VERIFY mismatches:", len(bad), bad[:5])
