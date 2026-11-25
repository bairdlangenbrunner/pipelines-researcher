#!/usr/bin/env python3
"""Stage the operators/owners tab into line with the official ownership export (Baird 2026-11-24).

The official export is the newest `Ownership tracker handoff - YYYY/MM/DD` tab of the backend
sheet: one row per ProjectID, `OwnerString` = "Name [pct]; Name [pct]; ...". This script reads it
and the LIVE `Pipeline operators/owners` tab, and stages every Owner<N> / Owner<N>% cell that
differs, as a style-only store the review app reads (tracker-wide scope, like the owner-style
stores), so the accepts go to the sheet through review_app/push.py.

How a row is compared:
  * the tab's non-blank Owner<N> slots, in order, against the export's owners, in order;
    blank slots in between are not a difference (P0729 keeps Gassled in Owner1 and the
    partners in Owner6..11);
  * the export's placeholders are not copied: an owner `unknown` with no tab owner, and a
    share `unknown %`, both match a blank cell (a percent cell holds a number, never text);
  * a share is compared as a number (`0.85%` on the tab vs `85.00%` in the export differs;
    `1` vs `100.00%` does not, since the tab's raw `1` is 100%).
A row whose owner COUNT differs is held, never re-slotted. A name the export spells with a
doubled legal form (`Bangladesh Petroleum Corporation Corp`) is held as an export error.
A name change needs refs for the new owner: pass them with --refs PID=url,url (they replace the
Owner [ref] cell, since the value they supported changes); a name change without refs is held.

  python scripts/stage_owner_export_sync.py --staging batches/owners-style/staging/update-owner-export-<date>/ \\
      --refs P8150=https://...,https://...
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_owner_gazetteer import EXPORT_TAB_RE, _sheets  # noqa: E402

OO_TAB = "Pipeline operators/owners"
OWN = [f"Owner{i}" for i in range(1, 12)]
PART = re.compile(r"^(.*?)\s*\[([^\]]*)\]\s*$")
DOUBLED_FORM = re.compile(r"\b(Corporation|Company|Limited)\s+(Corp|Co|Ltd)\b", re.I)


def parse(s):
    out = []
    for part in [p.strip() for p in (s or "").split(";") if p.strip()]:
        m = PART.match(part)
        out.append((m.group(1).strip(), m.group(2).strip()) if m else (part, ""))
    return out


def pct_num(p):
    p = (p or "").strip()
    if not p or "unknown" in p.lower():
        return None
    try:
        return round(float(p[:-1]) if p.endswith("%") else float(p) * 100, 4)
    except ValueError:
        return p


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--staging", required=True)
    ap.add_argument("--refs", action="append", default=[], help="PID=url,url for a name change")
    a = ap.parse_args(argv)
    refs = {}
    for r in a.refs:
        pid, _, urls = r.partition("=")
        refs[pid.strip()] = [u.strip() for u in urls.split(",") if u.strip()]

    G = _sheets()
    tabs = [t["title"] for t in G.list_tabs(G.PIPELINES_SHEET_KEY) if EXPORT_TAB_RE.match(t["title"])]
    title = max(tabs, key=lambda t: EXPORT_TAB_RE.match(t).groups())
    ho = G.read_tab_values(title, G.PIPELINES_SHEET_KEY)
    oo = G.read_tab_values(OO_TAB, G.PIPELINES_SHEET_KEY)
    # find the header row (row 0 of the tab is a filter-view banner)
    hi_row = next(i for i, r in enumerate(oo[:5]) if "ProjectID" in r)
    hdr = oo[hi_row]
    first_sheet_row = 3 if hi_row == 1 else hi_row + 2
    ci = {h: i for i, h in enumerate(hdr)}
    tab = {}
    for i, r in enumerate(oo[hi_row + 1:]):
        r = r + [""] * (len(hdr) - len(r))
        pid = r[ci["ProjectID"]].strip()
        if pid:
            tab[pid] = (first_sheet_row + i, r)

    hh = ho[0]
    hix = {h: i for i, h in enumerate(hh)}
    rows, held, counts = {}, [], collections.Counter()
    for n, r in enumerate(ho[1:], start=2):
        r = r + [""] * (len(hh) - len(r))
        pid = r[0].strip()
        want = [(nm, p) for nm, p in parse(r[hix["OwnerString"]])]
        want = [(nm, p) for nm, p in want if not (nm.lower() == "unknown")]
        if pid not in tab:
            counts["pid_not_in_tab"] += 1
            continue
        srow, x = tab[pid]
        have = [(c, x[ci[c]].strip(), x[ci[c + "%"]].strip()) for c in OWN if x[ci[c]].strip()]
        if len(have) != len(want):
            held.append({"pid": pid, "reason": "owner_count_differs", "tab": [h[1] for h in have],
                         "export": [w[0] for w in want], "export_row": n})
            counts["held_count"] += 1
            continue
        ch = {}
        for (col, hn, hp), (wn, wp) in zip(have, want):
            if hn != wn:
                if DOUBLED_FORM.search(wn):
                    held.append({"pid": pid, "reason": "export_name_doubled_legal_form", "col": col,
                                 "tab": hn, "export": wn, "export_row": n})
                    counts["held_export_error"] += 1
                elif not refs.get(pid):
                    held.append({"pid": pid, "reason": "name_change_without_refs", "col": col,
                                 "tab": hn, "export": wn, "export_row": n})
                    counts["held_no_refs"] += 1
                else:
                    ch[col] = {"old": hn, "new": wn, "action": "change", "tier": "high", "basis": "export",
                               "confidence": "high", "evidence": f"{title}, row {n}: {wn}", "refs": refs[pid]}
                    ch["Owner [ref]"] = {"old": x[ci["Owner [ref]"]].strip(), "new": ", ".join(refs[pid]),
                                         "action": "change", "tier": "high", "basis": "export",
                                         "confidence": "high", "refs": refs[pid],
                                         "evidence": f"refs naming {wn} as the owner; they replace the refs for {hn}"}
                    counts["name_changes"] += 1
            hv, wv = pct_num(hp), pct_num(wp)
            if wv is not None and hv != wv:
                ch[col + "%"] = {"old": hp, "new": f"{wv:.2f}%", "action": "change", "tier": "high",
                                 "basis": "export", "confidence": "high", "refs": [],
                                 "evidence": f"{title}, row {n}: {wn} [{wp}]"}
                counts["pct_fills" if not hp else "pct_changes"] += 1
        if ch:
            rows[pid] = {"pipeline": "", "segment": "", "fuel": "", "countries": "",
                         "sheet_row": srow, "tab": "operators_owners", "changes": ch}

    out = Path(a.staging)
    out.mkdir(parents=True, exist_ok=True)
    meta = {"batch": out.name, "mode": "update", "tracker": "both", "country": "", "style_only": True,
            "group_by": "name", "export_tab": title, "researched": dt.date.today().isoformat(),
            "method": "scripts/stage_owner_export_sync.py: live operators/owners tab vs the official ownership export",
            "summary": f"{sum(len(r['changes']) for r in rows.values())} cells on {len(rows)} ProjectIDs; {dict(counts)}"}
    (out / "staged_updates.json").write_text(json.dumps({"meta": meta, "rows": rows, "held_back": held},
                                                        ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(meta["summary"])
    for h in held:
        print("held", h)


if __name__ == "__main__":
    main()
