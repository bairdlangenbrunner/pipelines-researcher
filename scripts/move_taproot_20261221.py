"""One-off: Taproot Baja Pipeline System moves to the Oil/NGL tab (Baird 2026-12-21). Plan by default, --apply writes.
usage: python scripts/move_taproot_20261221.py [--apply]

1. Gas-tab P0386 (Baja System, Main Line) becomes a row on the Oil/NGL tab, keeping its ProjectID. It is written into the
   first pre-made formula row after the last ProjectID (values only; that row's formulas stay). Fuel = oil with new refs,
   PipelineType = both transmission and gathering. Location [ref] goes to StartLocation [ref] + EndLocation [ref] (the
   Oil/NGL tab has no Location [ref]); RouteCreator has no Oil/NGL column, so the creator goes into RouteNotes.
2. Gas-tab P2041 (Rattlesnake Extension, Fuel oil) is a duplicate of Oil/NGL P2041: its values and refs that the oil row
   lacks are merged onto the oil row (update SOP "Merging a duplicate row").
3. Both gas rows are copied as values to the end of "Removed oil/NGL/gas pipelines" with the reason in column A, then
   deleted from the gas tab (ProjectID re-checked just before each delete). Their operators/owners rows stay: the
   owners tab looks a ProjectID up on the gas tab first and the Oil/NGL tab second, and both IDs live on there.
Protocol: FORMULA read first (abort on a formula in a written cell), before/after backup CSV in notes/, RAW cell-scoped
writes, Researcher=CB + LastUpdated=today, readback verify."""
import csv, json, os, sys
from datetime import date, datetime
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__))
from apply_route_candidates import SHEET_ID, a1, gws
from append_new_rows import gws as sgws, meta   # spreadsheets.* (structural) calls

GAS, OIL, REM = "Gas pipelines", "Oil/NGL pipelines", "Removed oil/NGL/gas pipelines"
GAS_ID = 1020144097
TODAY = datetime.now(ZoneInfo("America/New_York")).date()
SERIAL = (TODAY - date(1899, 12, 30)).days
FS = "https://web.archive.org/web/20260412133530/https://www.fs.usda.gov/r02/arp/projects/archive/56007"
RIGZONE = "https://www.rigzone.com/news/taproot_inks_dj_basin_deal_with_mallard_exploration-02-jun-2020-162254-article/"
ESC = "https://energyspectrum.com/investments/taproot-energy-partners/"
BAJA_NOTE = ("CB 2026-12-21: Moved from the gas tab. The Baja System carries crude oil, produced water, and fresh water. "
             "Taproot's August 2018 launch release also planned natural gas gathering and processing. No later source "
             "mentions a gas line. A 2020 Forest Service permit for Taproot near Keota covers three lines: crude oil, "
             "fresh water, and produced water. Energy Spectrum lists its Taproot investment as sold in June 2026. "
             "The buyer was not found.")
RATTLE_NOTE = ("CB 2026-12-21: The gas tab held a duplicate row for this segment. Its values and refs were merged here, "
               "and the duplicate was removed. The Rattlesnake Extension carries crude oil.")
RATTLE_ROUTE = ("CB 2026-12-21: The west end of this straight line sits near Idaho Springs, outside Weld County. "
                "The line runs south from the Baja System inside Weld County, so the route needs redrawing.")
REASON = {"P2041": "CB: duplicate of P2041 on the Oil/NGL tab, Rattlesnake Extension, merged there 2026-12-21",
          "P0386": "CB: moved to the Oil/NGL tab 2026-12-21, a crude oil and water system with no gas line found"}

apply = "--apply" in sys.argv


def read(tab, render="FORMULA"):
    return gws("gws-gem", "get", "--params", json.dumps({"spreadsheetId": SHEET_ID, "range": f"'{tab}'",
               "valueRenderOption": render}))["values"]


def colmap(h):
    return {c: i for i, c in reversed(list(enumerate(h)))}


def find(rows, col, pid):
    hits = [i + 1 for i, r in enumerate(rows) if i > 2 and len(r) > col["ProjectID"] and r[col["ProjectID"]] == pid]
    assert len(hits) == 1, f"{pid}: {len(hits)} rows"
    return hits[0]


def get(rows, r, c):
    row = rows[r - 1]
    return row[c] if len(row) > c else ""


gas, oil = read(GAS), read(OIL)
gh, oh = gas[2], oil[2]
gc, oc = colmap(gh), colmap(oh)
g386, g2041 = find(gas, gc, "P0386"), find(gas, gc, "P2041")
o2041 = find(oil, oc, "P2041")
G = lambda r, name: get(gas, r, gc[name])
assert G(g386, "PipelineName") == G(g2041, "PipelineName") == "Taproot Baja Pipeline System"
assert G(g2041, "Fuel") == "oil" and G(g386, "Fuel") == "gas"

# the first pre-made formula row after the last ProjectID on the Oil/NGL tab
last = max(i + 1 for i, r in enumerate(oil) if i > 2 and len(r) > oc["ProjectID"] and str(r[oc["ProjectID"]]).strip())
onew = last + 1
for name in ("PipelineName", "ProjectID", "Status", "Fuel"):
    assert not str(get(oil, onew, oc[name])).strip(), f"row {onew} {name} not blank"
assert str(get(oil, onew, oc["StartYearEarliest"])).startswith("="), f"row {onew} is not a pre-made formula row"

writes = {}   # (row) -> {col: value}
writes[onew] = {
    "PipelineName": G(g386, "PipelineName"), "SegmentName": G(g386, "SegmentName"), "Wiki": G(g386, "Wiki"),
    "ProjectID": "P0386", "Researcher": "CB", "LastUpdated": SERIAL,
    "Fuel": "oil", "Fuel [ref]": ", ".join([RIGZONE, FS, ESC]),
    "PipelineType": "both transmission and gathering", "PipelineType [ref]": RIGZONE,
    "CountriesOrAreas": G(g386, "CountriesOrAreas"), "Status": G(g386, "Status"), "Status [ref]": G(g386, "Status [ref]"),
    "ResearcherNotes": (G(g386, "ResearcherNotes") + " " + BAJA_NOTE).strip(),
    "StartYear1": G(g386, "StartYear1"), "Start [ref]": G(g386, "Start [ref]"),
    "StartPrefecture/District": G(g386, "StartPrefecture/District"), "StartState/Province": G(g386, "StartState/Province"),
    "StartCountryOrArea": G(g386, "StartCountryOrArea"), "StartLocation [ref]": G(g386, "Location [ref]"),
    "EndPrefecture/District": G(g386, "EndPrefecture/District"), "EndState/Province": G(g386, "EndState/Province"),
    "EndCountryOrArea": G(g386, "EndCountryOrArea"), "EndLocation [ref]": G(g386, "Location [ref]"),
    "RouteType": G(g386, "RouteType"), "RouteAccuracy": G(g386, "RouteAccuracy"),
    "RouteNotes": f"CB 2026-12-21: Route drawn by {G(g386, 'RouteCreator')} as a straight line. It moved with the row from the gas tab.",
}
# every value cell P0386 holds on the gas tab must land somewhere on the oil row
carried = {"Location [ref]", "RouteCreator", "Researcher", "LastUpdated", "Fuel", "Fuel [ref]", "PipelineType", "ResearcherNotes"}
for i, name in enumerate(gh):
    v = get(gas, g386, i)
    if str(v).strip() and not str(v).startswith("=") and name not in carried:
        assert name in writes[onew], f"P0386 {name}={v!r} has no place in the plan"

O = lambda name: get(oil, o2041, oc[name])
merge = {"SegmentName": G(g2041, "SegmentName"), "ProposalYear": G(g2041, "ProposalYear"),
         "ProposalMonth": G(g2041, "ProposalMonth"), "Proposal [ref]": G(g2041, "Proposal [ref]"),
         "Status [ref]": G(g2041, "Status [ref]"), "Fuel [ref]": G(g2041, "Fuel [ref]"),
         "Start [ref]": G(g2041, "Start [ref]"), "Length [ref]": G(g2041, "Length [ref]"),
         "StartLocation [ref]": G(g2041, "Location [ref]"), "EndLocation [ref]": G(g2041, "Location [ref]")}
writes[o2041] = {}
for k, v in merge.items():
    cur = str(O(k)).strip()
    if not str(v).strip():
        continue
    if not cur:
        writes[o2041][k] = v
    elif k.endswith("[ref]"):   # additive
        add = [u.strip() for u in str(v).split(",") if u.strip() and u.strip() not in cur]
        if add:
            writes[o2041][k] = cur + ", " + ", ".join(add)
    else:
        assert str(cur) == str(v), f"P2041 {k}: oil {cur!r} vs gas {v!r}"
# values both rows hold must agree
for k in ("Status", "StartYear1", "LengthKnown", "LengthKnownUnits", "CountriesOrAreas", "StartState/Province"):
    assert str(O(k)) == str(G(g2041, k)), f"P2041 {k}: oil {O(k)!r} vs gas {G(g2041, k)!r}"
writes[o2041]["ResearcherNotes"] = (str(O("ResearcherNotes")).strip() + " " + RATTLE_NOTE).strip()
writes[o2041]["RouteNotes"] = (str(O("RouteNotes")).strip() + " " + RATTLE_ROUTE).strip()
writes[o2041]["Researcher"] = "CB"
writes[o2041]["LastUpdated"] = SERIAL

data, backup = [], []
for r, cells in writes.items():
    for name, v in cells.items():
        before = get(oil, r, oc[name])
        assert not str(before).startswith("="), f"formula in {name} row {r}"
        if str(before) == str(v):
            continue
        if isinstance(v, str) and v.isdigit() and name in ("ProposalYear", "ProposalMonth", "StartYear1"):
            v = int(v)
        data.append({"range": f"'{OIL}'!{a1(oc[name])}{r}", "values": [[v]]})
        backup.append([OIL, name, f"{a1(oc[name])}{r}", r, get(oil, r, oc["ProjectID"]) or "P0386", before, v])

# Removed tab: copy the two gas rows as values, reason in column A
gas_vals = read(GAS, "UNFORMATTED_VALUE")
rem = read(REM)
rem_next = len(rem) + 1
rem_rows = []
for k, (pid, r) in enumerate([("P2041", g2041), ("P0386", g386)]):
    vals = list(gas_vals[r - 1]) + [""] * (len(gh) - len(gas_vals[r - 1]))
    assert vals[gc["ProjectID"]] == pid
    vals[0] = REASON[pid]
    rem_rows.append((rem_next + k, pid, vals))
    backup.append([REM, "row", f"A{rem_next + k}", rem_next + k, pid, "", "appended"])
for pid, r in (("P2041", g2041), ("P0386", g386)):
    for i, name in enumerate(gh):
        v = get(gas, r, i)
        if str(v).strip():
            backup.append([GAS, name, f"{a1(i)}{r}", r, pid, v, "(row deleted)"])

for b in backup:
    if b[0] != GAS:
        print(" | ".join(str(x)[:140] for x in b))
print(f"\nOil/NGL cells: {len(data)} (new P0386 at row {onew}, P2041 at row {o2041})")
print(f"Removed tab rows: {[x[0] for x in rem_rows]}; gas rows to delete: P2041 row {g2041}, P0386 row {g386}")
if not apply:
    sys.exit("plan only; re-run with --apply")

out = f"notes/sheet-write-{TODAY}-taproot-move-to-oil.csv"
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["tab", "column", "cell", "sheet_row", "ProjectID", "before", "after"]); w.writerows(backup)
resp = gws("gws-gem-write", "batchUpdate", "--params", json.dumps({"spreadsheetId": SHEET_ID}),
           "--json", json.dumps({"valueInputOption": "RAW", "data": data}))
print("oil cells written:", resp.get("totalUpdatedCells"))
props = meta()
need = rem_rows[-1][0] - props[REM]["rowCount"]
if need > 0:   # the tab has no empty row left
    sgws("gws-gem-write", "batchUpdate", "--params", json.dumps({"spreadsheetId": SHEET_ID}), "--json",
         json.dumps({"requests": [{"appendDimension": {"sheetId": props[REM]["sheetId"], "dimension": "ROWS", "length": need}}]}))
rem_data = [{"range": f"'{REM}'!A{n}:{a1(len(v) - 1)}{n}", "values": [v]} for n, _, v in rem_rows]
resp = gws("gws-gem-write", "batchUpdate", "--params", json.dumps({"spreadsheetId": SHEET_ID}),
           "--json", json.dumps({"valueInputOption": "RAW", "data": rem_data}))
print("removed-tab cells written:", resp.get("totalUpdatedCells"))
# delete the gas rows, bottom first, re-checking the ProjectID just before each
for pid, r in sorted((("P2041", g2041), ("P0386", g386)), key=lambda x: -x[1]):
    chk = gws("gws-gem", "get", "--params", json.dumps({"spreadsheetId": SHEET_ID, "range": f"'{GAS}'!F{r}"}))
    assert chk["values"][0][0] == pid, f"row {r} now holds {chk['values']}"
    sgws("gws-gem-write", "batchUpdate", "--params", json.dumps({"spreadsheetId": SHEET_ID}), "--json",
         json.dumps({"requests": [{"deleteDimension": {"range": {"sheetId": GAS_ID, "dimension": "ROWS",
                                                                 "startIndex": r - 1, "endIndex": r}}}]}))
    print("deleted gas row", r, pid)
print("backup", out)
# readback
oil2, gas2, rem2 = read(OIL, "UNFORMATTED_VALUE"), read(GAS), read(REM)
bad = []
for d in data:
    cell = d["range"].split("!")[1]
    import re
    m = re.match(r"([A-Z]+)(\d+)", cell); col = sum((ord(c) - 64) * 26 ** i for i, c in enumerate(reversed(m.group(1)))) - 1
    got = get(oil2, int(m.group(2)), col)
    if str(got) != str(d["values"][0][0]):
        bad.append((cell, d["values"][0][0], got))
gpids = [r[gc["ProjectID"]] for r in gas2[3:] if len(r) > gc["ProjectID"]]
print("VERIFY oil mismatches:", len(bad), bad[:5])
print("VERIFY gas tab still holds:", [p for p in ("P0386", "P2041") if p in gpids])
print("VERIFY removed rows:", [get(rem2, n, 5) for n, _, _ in rem_rows])
