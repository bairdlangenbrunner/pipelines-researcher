"""One-off: Double E "Original Proposal (Oil Pipeline)", P7830, moves to the Liquid pipelines tab (Baird 2026-12-28). Plan by default, --apply writes.
usage: python scripts/move_double_e_20261228.py [--apply]

Same steps as move_taproot_20261221.py: append the row to the liquids tab with its ProjectID (formulas copied down from the last row), copy the gas row as values to the Removed tab with the reason in column A, then delete the gas row after re-checking its ProjectID. The operators/owners row stays, since that tab looks an ID up on both tracker tabs.
PreviousFuel, ConversionYear and Conversion [ref] stay blank: the conversion was planned, cancelled, and covered 39 percent of the length (docs/liquids/README.md, "Converted pipelines"). The reused gas pipe goes in ResearcherNotes."""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from append_new_rows import SHEET_ID, a1, formula_template, get_range, gws, meta, rerow, selftest_rerow, stamp_values, tail_state

GAS, LIQ, REM, PID = "Gas pipelines", "Liquid pipelines", "Removed oil/NGL/gas pipelines", "P7830"
NOTE = ("CB 2026-12-28: Moved from the gas tab. This was a proposed crude oil pipeline and was never a gas pipeline in service. "
        "Part of it would have reused gas pipe. The plan was 584 miles from Cushing, Oklahoma to Houston, Texas. "
        "About 230 miles would have been an existing Energy Transfer natural gas pipeline converted to crude oil. "
        "The other 354 miles would have been new. The project was cancelled in 2011, so the conversion did not happen under this project. "
        "The previous fuel and conversion year are blank for that reason. "
        "The end state on this row says New Mexico, but the sources give Houston or the Gulf Coast. It needs correcting.\n\n"
        "Where to find it\n"
        "- Enterprise and Energy Transfer press release, May 26, 2011, paragraphs on the route and design: https://www.theautochannel.com/news/2011/05/25/534350-enterprise-and-energy-transfer-begin-open-commitment-period-for-cushing.html\n"
        "- Hydrocarbon Processing, May 2011, same figures: https://hydrocarbonprocessing.com/news/2011/05/shipper-commitments-sought-for-proposed-cushing-to-houston-crude-oil-pipeline/")
REASON = "CB: moved to the Liquid pipelines tab 2026-12-28, a cancelled crude oil proposal that was never a gas pipeline"
MAP = {"Location [ref]": ["StartLocation [ref]", "EndLocation [ref]"]}
NOT_CARRIED = {"RouteCreator"}   # no such column on the liquids tab; there is no drawn route
apply = "--apply" in sys.argv
P = {"spreadsheetId": SHEET_ID}

props = meta()
gp, lp = props[GAS], props[LIQ]
gh = get_range(f"'{GAS}'!A3:{a1(gp['gridProperties']['columnCount'] - 1)}3")[0]
F = a1(gh.index("ProjectID"))
def hits(tab, col):
    return [i for i, r in enumerate(get_range(f"'{tab}'!{col}1:{col}"), 1) if r and str(r[0]).strip() == PID]
grow, = hits(GAS, F)
grng = f"'{GAS}'!A{grow}:{a1(len(gh) - 1)}{grow}"
g = get_range(grng)[0]; g += [""] * (len(gh) - len(g))
gv = get_range(grng, "UNFORMATTED_VALUE")[0]; gv += [""] * (len(gh) - len(gv))
G = dict(zip(gh, g))
assert G["Fuel"] == "oil" and G["Status"] == "cancelled" and "Original Proposal" in G["SegmentName"] and not G.get("ResearcherNotes")
lh, tail = tail_state(LIQ, 3, lp)
last = lp["rowCount"]; new = last + 1
assert not hits(LIQ, a1(lh.index("ProjectID"))), "already on the liquids tab"
assert str(tail[last][lh.index("ProjectID")]).startswith("P"), "last grid row is not a real row"
selftest_rerow(lh, tail, [last - 1, last])
formulas = {k: rerow(v, last, new) for k, v in formula_template(lh, tail, last).items()}

cells = {}
for k, v in G.items():
    if not k or not str(v).strip() or str(v).startswith("=") or v is False or k in NOT_CARRIED:
        continue
    for t in MAP.get(k, [k]):
        assert t in lh and t not in formulas, f"{k}={v!r} has no place on the liquids tab"
        cells[t] = v
cells.update(stamp_values(), ResearcherNotes=NOTE, Disrupted=False)

for k, v in cells.items(): print(f"{a1(lh.index(k))}{new} {k}: {str(v)[:150]}")
print(f"{len(formulas)} formulas copied from row {last}: {sorted(formulas)}")
rem_next = len(get_range(f"'{REM}'")) + 1
print(f"insert liquids row {new}; copy to Removed row {rem_next} (grid {props[REM]['rowCount']}); delete gas row {grow}")
if not apply:
    sys.exit("plan only; re-run with --apply")

rv = list(gv); assert not str(rv[0]).strip(); rv[0] = REASON
out = f"notes/sheet-write-2026-12-28-double-e-move-to-liquids.csv"
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["tab", "column", "cell", "sheet_row", "ProjectID", "before", "after"])
    w.writerows([LIQ, k, f"{a1(lh.index(k))}{new}", new, PID, "", v] for k, v in {**cells, **formulas}.items())
    w.writerow([REM, "row", f"A{rem_next}", rem_next, PID, "", "appended"])
    w.writerows([GAS, k, f"{a1(i)}{grow}", grow, PID, g[i], "(row deleted)"] for i, k in enumerate(gh) if str(g[i]).strip())

def structural(reqs): return gws("gws-gem-write", "batchUpdate", "--params", json.dumps(P), "--json", json.dumps({"requests": reqs}))
def values(data, opt): return gws("gws-gem-write", "values", "batchUpdate", "--params", json.dumps(P), "--json", json.dumps({"valueInputOption": opt, "data": data}))
assert meta()[LIQ]["rowCount"] == last, "liquids tab changed since the plan"
structural([{"insertDimension": {"range": {"sheetId": lp["sheetId"], "dimension": "ROWS", "startIndex": last, "endIndex": new}, "inheritFromBefore": True}}])
rng = lambda k: f"'{LIQ}'!{a1(lh.index(k))}{new}"
print("values", values([{"range": rng(k), "values": [[v]]} for k, v in cells.items()], "RAW").get("totalUpdatedCells"))
print("formulas", values([{"range": rng(k), "values": [[v]]} for k, v in formulas.items()], "USER_ENTERED").get("totalUpdatedCells"))
if rem_next > props[REM]["rowCount"]:
    structural([{"appendDimension": {"sheetId": props[REM]["sheetId"], "dimension": "ROWS", "length": rem_next - props[REM]["rowCount"]}}])
assert not get_range(f"'{REM}'!A{rem_next}:EZ{rem_next}"), "Removed row not empty"
print("removed tab", values([{"range": f"'{REM}'!A{rem_next}:{a1(len(rv) - 1)}{rem_next}", "values": [rv]}], "RAW").get("totalUpdatedCells"))

# both copies must read back right before the gas row goes
def row(tab, n, width, render):
    r = (get_range(f"'{tab}'!A{n}:{a1(width - 1)}{n}", render) or [[]])[0]
    return r + [""] * (width - len(r))
L = dict(zip(lh, row(LIQ, new, len(lh), "FORMULA")))
bad = [k for k, v in {**cells, **formulas}.items() if str(L[k]) != str(v)]
badr = [gh[i] for i, (x, y) in enumerate(zip(row(REM, rem_next, len(rv), "UNFORMATTED_VALUE"), rv)) if str(x) != str(y)]
print("mismatches: liquids", bad, "removed", badr)
if bad or badr: sys.exit("STOP: gas row not deleted")
grow, = hits(GAS, F)
before = meta()[GAS]["rowCount"]
structural([{"deleteDimension": {"range": {"sheetId": gp["sheetId"], "dimension": "ROWS", "startIndex": grow - 1, "endIndex": grow}}}])
print("deleted gas row", grow, "| gas rows", before, "->", meta()[GAS]["rowCount"], "| P7830 on gas:", hits(GAS, F), "liquids:", hits(LIQ, a1(lh.index("ProjectID"))))
V = dict(zip(lh, row(LIQ, new, len(lh), "FORMATTED_VALUE")))
print(json.dumps({k: v[:90] for k, v in V.items() if v}, ensure_ascii=False, indent=0))
print("record", out)
