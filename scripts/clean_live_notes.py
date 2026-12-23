"""Take script messages ([QC] ..., tier arithmetic) out of ResearcherNotes on the live sheet. Baird authorizes each run.
usage: python scripts/clean_live_notes.py [--tab "Gas pipelines"] [--apply]
Only the script text goes; a person's words stay as they were. Reads with FORMULA; a formula cell or a note that would
end up empty stops the run. Writes a before/after backup CSV to notes/, RAW cell-scoped ranges, LastUpdated on every
touched row (Researcher stays: no research is involved), then re-reads and verifies."""
import argparse, csv, json, os, sys
from datetime import date, datetime
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from apply_route_candidates import SHEET_ID, a1, gws, batch_get
from clean_notes import _join, split_note

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--tab", default="Gas pipelines")
ap.add_argument("--apply", action="store_true")
A = ap.parse_args()
T, now = A.tab, datetime.now(ZoneInfo("America/New_York"))
serial = (now.date() - date(1899, 12, 30)).days
rows = gws("gws-gem", "get", "--params", json.dumps({"spreadsheetId": SHEET_ID, "range": f"'{T}'",
           "valueRenderOption": "FORMULA", "majorDimension": "ROWS"}))["values"]
h = rows[2]
pc, nc, lc = (h.index(c) for c in ("ProjectID", "ResearcherNotes", "LastUpdated"))


def cell(r, c):
    return r[c] if len(r) > c else ""


data, log = [], []
for n, r in enumerate(rows[3:], start=4):
    old = cell(r, nc)
    if not isinstance(old, str) or not old:
        continue
    _, msgs = split_note(old)
    if not msgs:
        continue
    new = old                       # delete only: split_note's plain-word replacements are not for the live sheet
    for m in msgs:
        assert m in new, f"{cell(r, pc)}: script text not found word for word: {m[:80]}"
        i = new.index(m)
        new = _join(new[:i], "", new[i + len(m):])
    new = new.strip()
    assert not split_note(new)[1], f"{cell(r, pc)}: script text left behind"
    for v in (old, cell(r, lc)):
        assert not str(v).startswith("="), f"formula cell on row {n}"
    assert new.strip(), f"{cell(r, pc)}: the note would end up empty"
    for c, name, b, a in ((nc, "ResearcherNotes", old, new), (lc, "LastUpdated", cell(r, lc), serial)):
        if a != b:
            data.append({"range": f"'{T}'!{a1(c)}{n}", "values": [[a]]})
            log.append([T, f"{a1(c)}{n}", cell(r, pc), name, b, a])
print(sum(x[3] == "ResearcherNotes" for x in log), "notes,", len(data), "cells in all")
out = (f"notes/sheet-backup-{now:%Y-%m-%d-%H%M}-{T.split()[0].lower()}-script-text-in-notes.csv" if A.apply
       else "work/clean_live_notes_plan.csv")
with open(out, "w", newline="") as f:
    csv.writer(f).writerows([["tab", "cell", "ProjectID", "column", "before", "after"]] + log)
print(out)
if not A.apply:
    sys.exit(print("plan only; re-run with --apply to write"))
for i in range(0, len(data), 100):
    gws("gws-gem-write", "batchUpdate", "--params", json.dumps({"spreadsheetId": SHEET_ID}),
        "--json", json.dumps({"valueInputOption": "RAW", "data": data[i:i + 100]}))
got = batch_get(T, [d["range"].split("!")[1] for d in data], "UNFORMATTED_VALUE")
bad = [d["range"] for d, g in zip(data, got) if (g[0][0] if g and g[0] else None) != d["values"][0][0]]
print("written", len(data), "| mismatches on re-read:", len(bad), bad[:5])
