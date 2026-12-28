"""Put a built liquids ownership handoff on the backend sheet as a new tab and point the Liquid pipelines Parent and OwnerEntityIDs formulas at it.

    python scripts/publish_liquids_ownership_handoff.py notes/liquids-ownership-handoff-YYYY-MM-DD.csv [--apply]

Plan by default. --apply writes to the live sheet: ask Baird first, every time. First run authorized by Baird 2026-12-28.
Only cells that hold a formula are changed; a typed value (P7996 OwnerEntityIDs) is left alone. Before/after goes to notes/sheet-write-<date>-liquids-ownership-formulas.csv."""
import csv, json, re, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from append_new_rows import SHEET_ID, a1, get_range, gws, meta

src = Path(sys.argv[1]); apply = "--apply" in sys.argv
day = re.search(r"(\d{4}-\d\d-\d\d)\.csv$", src.name)[1]
TAB, LIQ = f"Liquids ownership from database - {day.replace('-', '/')}", "Liquid pipelines"
P = json.dumps({"spreadsheetId": SHEET_ID})
rows = list(csv.reader(open(src, encoding="utf-8")))
assert rows[0][:5] == ["ProjectID", "OwnerString", "ParentString", "OwnerEntityIDString", "ParentEntityIDString"] and len({r[0] for r in rows}) == len(rows)

def formula(col, r):
    c, dflt = {"Parent": ("C", "unknown [unknown %]"), "OwnerEntityIDs": ("D", "unknown")}[col]
    return f"=IFERROR(INDEX('{TAB}'!${c}$2:${c}, MATCH(F{r},'{TAB}'!$A$2:$A,0))&\"\", \"{dflt}\")"

def state(render):
    n = meta()[LIQ]["rowCount"]; h = get_range(f"'{LIQ}'!A3:DZ3")[0]
    assert h[5] == "ProjectID"
    g = lambda c: [x[0] if x else "" for x in get_range(f"'{LIQ}'!{a1(c)}4:{a1(c)}{n}", render)]
    out = {k: g(h.index(k)) for k in ("ProjectID", "Parent", "OwnerEntityIDs")}
    for k in out: out[k] += [""] * (n - 3 - len(out[k]))
    return h, out

m = meta(); assert TAB not in m, "tab already exists"
h, F = state("FORMULA"); _, V = state("FORMATTED_VALUE")
pids = F["ProjectID"]; have = {r[0] for r in rows[1:]}
print("liquids rows", len(pids), "| not in the CSV:", [p for p in pids if p not in have], "| CSV rows gone from the tab:", len(have - set(pids)))
todo = {c: [i for i, v in enumerate(F[c]) if str(v).startswith("=")] for c in ("Parent", "OwnerEntityIDs")}
print({c: (len(t), "typed values kept:", [(pids[i], F[c][i]) for i in range(len(pids)) if i not in set(t)]) for c, t in todo.items()})
print("new tab", TAB, len(rows), "x", len(rows[0])); print(formula("Parent", 4))
if not apply: sys.exit("plan only; re-run with --apply")

new = gws("gws-gem-write", "batchUpdate", "--params", P, "--json", json.dumps({"requests": [{"addSheet": {"properties": {
    "title": TAB, "index": m["Ownership tracker handoff - 2026/11/24"]["index"] + 1, "gridProperties": {"rowCount": len(rows), "columnCount": len(rows[0]), "frozenRowCount": 1}}}}]}))
sid = new["replies"][0]["addSheet"]["properties"]["sheetId"]
gws("gws-gem-write", "batchUpdate", "--params", P, "--json", json.dumps({"requests": [
    {"repeatCell": {"range": {"sheetId": sid}, "cell": {"userEnteredFormat": {"textFormat": {"fontFamily": "Calibri", "fontSize": 10}}}, "fields": "userEnteredFormat.textFormat"}},
    {"repeatCell": {"range": {"sheetId": sid, "endRowIndex": 1}, "cell": {"userEnteredFormat": {"textFormat": {"fontFamily": "Calibri", "fontSize": 10, "bold": True}}}, "fields": "userEnteredFormat.textFormat"}}]}))
def put(data, opt): gws("gws-gem-write", "values", "batchUpdate", "--params", P, "--json", json.dumps({"valueInputOption": opt, "data": data}))
for i in range(0, len(rows), 500):
    put([{"range": f"'{TAB}'!A{i + 1}", "values": rows[i:i + 500]}], "RAW")
back = [r + [""] * (len(rows[0]) - len(r)) for r in get_range(f"'{TAB}'!A1:G{len(rows)}", "UNFORMATTED_VALUE")]
assert back == rows, "new tab does not read back the same; formulas not touched"
print("new tab reads back identical, sheetId", sid)

_, now = state("FORMULA"); assert now == F, "liquids tab changed since the plan; formulas not touched"
for c, t in todo.items():       # runs of consecutive rows, 700 cells a call
    runs = []
    for i in t:
        if runs and runs[-1][-1] == i - 1 and len(runs[-1]) < 700: runs[-1].append(i)
        else: runs.append([i])
    L = a1(h.index(c))
    for run in runs:
        put([{"range": f"'{LIQ}'!{L}{run[0] + 4}:{L}{run[-1] + 4}", "values": [[formula(c, i + 4)] for i in run]}], "USER_ENTERED")
_, F2 = state("FORMULA"); _, V2 = state("FORMATTED_VALUE")
want = {r[0]: r for r in rows}
bad = [(c, pids[i], V2[c][i]) for c, t in todo.items() for i in t if F2[c][i] != formula(c, i + 4) or V2[c][i] != want.get(pids[i], ["", "", "unknown [unknown %]", "unknown"])[2 if c == "Parent" else 3]]
kept = all(F2[c][i] == F[c][i] for c, t in todo.items() for i in set(range(len(pids))) - set(t))
out = f"notes/sheet-write-{day}-liquids-ownership-formulas.csv"
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["tab", "column", "cell", "sheet_row", "ProjectID", "before_value", "after_value", "before_formula", "after_formula"])
    w.writerows([LIQ, c, f"{a1(h.index(c))}{i + 4}", i + 4, pids[i], V[c][i], V2[c][i], F[c][i], F2[c][i]] for c, t in todo.items() for i in t)
print("mismatches", len(bad), bad[:5], "| typed values kept", kept, "| ProjectIDs unchanged", F2["ProjectID"] == pids)
print({c: Counter("unknown" if x.startswith("unknown") and ";" not in x else "partly" if "unknown [" in x or x.endswith("unknown") else "known" for x in V2[c]) for c in todo}); print(out)
