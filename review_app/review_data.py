"""
Build the review app's dataset (work/review_data.json) for one scope from its pending
staging dirs.

    python review_app/review_data.py --country "Russia" --commodity gas \
        [--dirs DIR ...] [--exclude-pids P1,P2] [--snapshot PATH] [--out PATH]
    python review_app/review_data.py --country Russia --country "United States" --commodity gas
    python review_app/review_data.py [--commodity gas] [--include-done]    # the review-app batch

With no --country the countries come from the review-app batch (batches/review-app/manifest.json,
see review_app/scopes.py): every included country's staging dirs, discovered fresh, so a new batch
for an included country comes in on the next build. A country whose every line and asked item has
a person's decision (or whose lines are all in the backend already) is dropped from that dataset
unless --include-done; `scope.country_status` lists every country either way.

--country repeats (or takes a comma list): one dataset over every country's staging dirs, each
pipeline card tagged with the batch countries it came from (`scope_countries`) so the UI can
filter by country. Scope-level items get one card per country.

Sources, per staging dir: staged_resolutions.json, staged_new.json, qc_flags.json,
escalations.json and staged_updates.json. Of staged_updates.json only an owner-style store
(meta.style_only) is read; a country update store is counted in `stats["updates_skipped"]`.
NEVER staged_actions.json (a render-only re-join of the same records: reading it would double
every carried record) and never *.prior.json (backups). Only those five exact filenames are
opened, so both stay ignored by construction.

Kinds (docs/plans/2026-09-30_review-app.md, "Facts" item 2):
  lines  ref / fill / status / oo / route / new_row   (one decision each; push candidates)
  items  concern / routeqc / route_suggestion / monitor / flag / escalation /
         unresolved / confirmed / other              (a call + note, never a cell write)
`oo` is a modifier: a ref/fill/status record with tab == "operators_owners" is kind "oo"
and its current values come from the owners snapshot by ProjectID. A record that fits
no kind becomes an item of kind "other" and is counted -- never dropped. The ONE deliberate
exception: sheet-vs-wiki diff records (`__WIKIDIFF__`, scripts/wiki_alignment.py) are left
out of the dataset and counted in `stats["wikidiff_skipped"]` (Baird 2026-10-02: the wiki
will be updated automatically and is expected to drift from the sheet; a disagreement is not
a decision for a reviewer). Also left out for now (Baird 2026-10-02): route-QC records
(`__ROUTEQC__`) and every recon staging dir (`recon-*`, e.g. Iraq's recon-gulfpub-followup),
counted in `stats["routeqc_skipped"]` / `stats["recon_skipped"]`. Re-enable by setting
`SKIP_ROUTEQC` / `SKIP_RECON_DIRS` to False.

Read-only over batches/ and data/. Deterministic apart from `built`.
"""
import argparse
import csv
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
for _p in (ROOT / "scripts", ROOT / "review_app"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import duplicates  # noqa: E402
import entity_style  # noqa: E402
import paths  # noqa: E402
import route_provenance  # noqa: E402
import route_state  # noqa: E402
import scopes  # noqa: E402
import staged_store  # noqa: E402
import store  # noqa: E402
from trackers.pipelines.config import asks_identity, make_key  # noqa: E402  (store puts ../gem-review-app on sys.path)
from clean_notes import clean_store  # noqa: E402
from ref_pairs import OO_PRIMARY  # noqa: E402
from adapter_base import geodesic_km  # noqa: E402
from build_ref_workbook import J, _annotate_kept_refs, _ref_cell_text  # noqa: E402

OO_TAB = "operators_owners"
LINE_KINDS = ("ref", "fill", "status", "oo", "route", "new_row")
ITEM_KINDS = ("dedupe", "concern", "routeqc", "route_suggestion", "monitor", "flag",
              "escalation", "unresolved", "confirmed", "other")
SKIP_ROUTEQC = True        # route-QC records stay out of the app for now (Baird 2026-10-02)
SKIP_RECON_DIRS = True     # recon-* staging dirs stay out of the app for now (Baird 2026-10-02)
SKIP = "skip"              # classify() group for records the app leaves out on purpose (wiki diffs)
_REF_CLASSES = {"REFS_ADDED", "REVERIFIED", "DEAD_LINK", "REF_BLOCKED", "REF_UNSUPPORTED"}
# A ref the checker could not read, or that does not state the value, with no replacement URL found.
# Baird 2026-10-02: research never proposes removing a ref, so there is nothing to decide on a line;
# it is a concern (a person opens the ref and checks) and the sheet keeps the ref.
_NO_FIX_VERDICTS = {"DEAD_LINK", "REF_BLOCKED", "REF_UNSUPPORTED"}
_REF_CHECK_TEXT = {
    "REF_UNSUPPORTED": "The page loads, but the check did not find the value on it. The reference stays on the sheet. "
                       "Please open it and check the value, or find another source that states it.",
    "REF_BLOCKED": "The checker could not open this page. The reference stays on the sheet. "
                   "Please open it and check that it states the value.",
    "DEAD_LINK": "The page is gone and no replacement was found. The reference stays on the sheet. "
                 "Please check the value, or find another source that states it.",
}
_NO_COL = 10 ** 6          # sort position for a column the snapshot does not have
_OO_OFFSET = 10 ** 4       # owners-tab columns sort after every tracker column
INFO_KINDS = {"confirmed"}  # items nobody is asked to call (the page's INFO_KINDS, from the shared config)
SCOPE_PID = "scope"        # pseudo-card for escalations / pid-less flags
DUP_PID = "dup:"           # card id prefix for a duplicates card: one card per group of duplicates.json
NAME_PID = "name:"         # card id prefix for a NAME card: one card per current owner spelling (a style store)
TRACKER_WIDE = staged_store.TRACKER_WIDE   # the "*" country of the tracker-wide scope (style stores)
COMMODITY_GLOB = {"gas": "GGIT_gas_snapshot_*.csv", "oil": "GOIT_oil_ngl_snapshot_*.csv"}


# ---------------------------------------------------------------- snapshots

def _month_nums(vals):
    """Month columns hold the number 1-12, never a name (Baird 2026-10-14): scrub on the way in."""
    from months import month_number
    out = dict(vals or {})
    for c, v in out.items():
        if "Month" in str(c) and "[ref]" not in str(c) and str(v).strip():
            n = month_number(v)
            if n is not None:
                out[c] = n
    return out


def _read_csv(path, header_idx):
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    header = rows[header_idx]
    data = []
    for j in range(header_idx + 1, len(rows)):
        row = rows[j] + [""] * (len(header) - len(rows[j]))
        # sheet row == 1-based file record number (header at index 2 -> first data row 4)
        data.append((j + 1, dict(zip(header, row))))
    return header, data


class Snapshot:
    """One tab's rows: by ProjectID, each PID -> [(sheet_row, {col: value})]."""

    def __init__(self, path, header_idx):
        self.path = Path(path) if path else None
        self.header, self.rows, self.by_pid = [], [], defaultdict(list)
        self.col_idx = {}
        if self.path and self.path.exists():
            self.header, self.rows = _read_csv(self.path, header_idx)
            self.col_idx = {c: i for i, c in enumerate(self.header)}
            for sr, row in self.rows:
                pid = row.get("ProjectID", "").strip()
                if pid:
                    self.by_pid[pid].append((sr, row))

    def row(self, pid, sheet_row):
        """(resolved_sheet_row, row_dict, moved) for a PID; None if the PID is absent.
        A PID with several rows: the record's own row if it is one of them, else the
        first (moved=True)."""
        rows = self.by_pid.get(pid)
        if not rows:
            return None
        for sr, row in rows:
            if sr == sheet_row:
                return sr, row, False
        sr, row = rows[0]
        return sr, row, True


def _pick_snapshot(commodity, recorded, data_dir, override=None):
    """The NEWEST data/<commodity> snapshot (current values should be live-ish; sheet rows are
    re-resolved by ProjectID anyway), or --snapshot. `recorded` (what the staging dirs named)
    is kept on the dataset as scope.recorded_snapshot and is only the fallback when the data
    dir holds no snapshot for the commodity."""
    if override:
        return Path(override)
    found = sorted(Path(data_dir).glob(COMMODITY_GLOB[commodity]))
    if found:
        return found[-1]
    cands = [Path(data_dir) / c for c in recorded if c and (Path(data_dir) / c).exists()]
    return max(cands, key=lambda p: p.name) if cands else None


def _pick_owners(recorded, tracker_path, data_dir):
    """Owners snapshot with the tracker snapshot's stamp, else the newest, else a recorded one."""
    if tracker_path:
        stamp = tracker_path.stem.rsplit("_", 1)[-1]
        p = Path(data_dir) / f"GEM_operators_owners_snapshot_{stamp}.csv"
        if p.exists():
            return p
    found = sorted(Path(data_dir).glob("GEM_operators_owners_snapshot_*.csv"))
    if found:
        return found[-1]
    cands = [Path(data_dir) / c for c in recorded if c and (Path(data_dir) / c).exists()]
    return max(cands, key=lambda p: p.name) if cands else None


# ---------------------------------------------------------------- helpers
def _same(a, b):
    a, b = str(a if a is not None else "").strip(), str(b if b is not None else "").strip()
    if a == b:
        return True
    try:
        return float(a.replace(",", "")) == float(b.replace(",", ""))
    except ValueError:
        return False


def _same_displayed(shown, proposed):
    """The snapshot holds the sheet's FORMATTED values, so a cell stored as 5.516 but formatted
    to two decimals reads 5.52. A proposed value that rounds to what is shown, at the shown
    precision (two or more decimals shown), is treated as on the sheet (a 5.516 push of 2026-10-02 sat in the queue as
    "5.52 now" for that reason). Needs more decimals proposed than shown."""
    a, b = str(shown if shown is not None else "").strip(), str(proposed if proposed is not None else "").strip()
    try:
        fa, fb = float(a.replace(",", "")), float(b.replace(",", ""))
    except ValueError:
        return False
    da = len(a.split(".")[1]) if "." in a else 0
    db = len(b.split(".")[1]) if "." in b else 0
    return da >= 2 and db > da and round(fb, da) == fa


def _urls(text):
    return [u.strip() for u in (text or "").replace("\n", ",").split(",") if u.strip().startswith("http")]


def _db_refs(snap, own, pid):
    """{link: {"X [ref]": [rows]}}: every link the backend sheet holds now for one ProjectID, so the page
    can say whether a proposed source is already in the sheet and where. A tracker row is its sheet row
    number; an owners tab cell is `owners tab X [ref]` and its row `o<number>`, since the tabs number rows apart."""
    out = {}
    for tab, pre, rp in ((snap, "", ""), (own, "owners tab ", "o")):
        for sr, row in (tab.by_pid.get(pid, []) if tab else []):
            for col, text in row.items():
                if not (col and str(col).endswith("[ref]")):
                    continue
                for u in _urls(text):
                    rows = out.setdefault(u, {}).setdefault(pre + col, [])
                    r = f"{rp}{sr}" if rp else sr
                    if r not in rows:
                        rows.append(r)
    return out


def _host(u):
    h = urlparse(u).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def _listish(v):
    """proposed_refs is a list; tolerate a stray string (milestone-0 drift)."""
    if isinstance(v, list):
        return v
    return [v] if v else []


def _read_json(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    clean_store(d)          # engine messages never reach a card, whatever wrote the store (Baird 2026-12-23)
    return d


def _rel(d, root):
    d = Path(d).resolve()
    try:
        return str(d.relative_to(Path(root).resolve().parent))
    except ValueError:
        return str(d)


# ---------------------------------------------------------------- classification
# Older FILL records name value columns by shorthand that is not a snapshot header.
# Display-only aliases so `current` / in_backend still resolve (Location has no 1:1 alias).
# never alias bare Start/End: R4a/R5 used `Start` for the year, R4b for the location
_ALIAS = {"Length": "LengthKnown", "LengthUnits": "LengthKnownUnits"}


def _cell(row, col):
    if col in row:
        return row[col]
    return row.get(_ALIAS.get(col, ""), "")


def _has_col(tab, col):
    return col in tab.col_idx or _ALIAS.get(col) in tab.col_idx


def _is_oo(r):
    """tab == operators_owners, derived from the ref col when an older record lacks `tab`
    (same rule as staged_store._with_tab)."""
    return r.get("tab") == OO_TAB or (not r.get("tab") and (r.get("ref_col") or "") in OO_PRIMARY)


def classify(r):
    """-> ('line'|'item'|SKIP, kind) for a staged_resolutions record."""
    rc, ci, co = r.get("ref_col") or "", r.get("class_in") or "", r.get("class_out") or ""
    oo = _is_oo(r)
    if rc == "__VALIDITY__" or ci == "VALIDITY":
        return "item", ("confirmed" if (r.get("concern_type") or "none") == "none" else "concern")
    if rc == "__WIKIDIFF__" or ci == "WIKIDIFF":
        return SKIP, "wikidiff"            # not a review-app item (module docstring)
    if rc == "__ROUTEQC__" or ci == "ROUTEQC":
        return (SKIP if SKIP_ROUTEQC else "item"), "routeqc"
    if rc == "__ROUTE__" or ci == "ROUTE":
        if co == "ROUTE_CANDIDATE":
            return "line", "route"
        if co in ("ROUTE_SUGGESTED", "ROUTE_PARTIAL"):
            return "item", "route_suggestion"
        return "item", "other"
    if rc == "__STATUS__" or ci == "STATUS":
        if co in ("CHANGE_PROPOSED", "STALE"):
            return "line", "oo" if oo else "status"
        if co == "CONFIRMED":
            return "item", "confirmed"
        if co == "UNRESOLVED":
            return "item", "unresolved"
        return "item", "other"
    if co == "UNRESOLVED":
        return "item", "unresolved"
    if co == "CONFIRMED":
        return "item", "confirmed"
    if ci in ("FILL", "MISSING_REF_NO_COLUMN") and co == "REFS_ADDED":
        return "line", "oo" if oo else "fill"
    if co in _REF_CLASSES and rc:
        if co in _NO_FIX_VERDICTS and not _listish(r.get("proposed_refs")):
            return "item", "concern"          # nothing to add: a person has to open the ref (Baird 2026-10-02)
        return "line", "oo" if oo else "ref"
    return "item", "other"


def _fill_colid(r):
    """A fill's column id: EVERY value column the record proposes a non-empty value for, joined
    with `+` in `value_cols` order (`ProposalYear+ProposalMonth`); a single column stays bare
    (`Capacity`). Until 2026-10-01 this was the first value column alone, so a fill whose only
    changed column was ProposalMonth was logged under `…|ProposalYear` (P6011) and the ledger
    could not say what had been accepted; `publish.carry_forward` maps those legacy keys onto the
    new ones."""
    vals = _month_nums(r.get("values"))
    order = list(r.get("value_cols") or []) + [c for c in vals if c not in (r.get("value_cols") or [])]
    cols = [c for c in order if str(vals.get(c) if vals.get(c) is not None else "").strip()]
    if not cols:
        return r.get("primary_value_col") or next(iter(vals), "") or (r.get("ref_col") or "")
    return "+".join(cols)


def _colid(r, kind):
    """The last element of the dedupe key: ref_col, or the value column(s) for a fill."""
    rc = r.get("ref_col") or ""
    if kind == "status":
        return "__STATUS__"
    if kind == "route":
        return "__ROUTE__"
    if kind == "fill":
        return _fill_colid(r)
    if kind == "oo":
        return "oo:" + (rc or r.get("primary_value_col") or "")
    if kind == "concern":
        if rc and not rc.startswith("__"):     # a ref nobody could check, not a validity concern
            return f"ref-check:{rc}"
        return f"__VALIDITY__:{r.get('concern_type', '')}"
    if kind == "confirmed" and (rc == "__VALIDITY__" or r.get("class_in") == "VALIDITY"):
        return "__VALIDITY__:none"
    if kind == "routeqc":
        return f"__ROUTEQC__:{r.get('check', '')}"
    if kind == "route_suggestion":
        return f"__ROUTE__:{r.get('class_out', '')}"
    if kind in ("unresolved", "confirmed", "other") and r.get("class_in") == "FILL":
        # same ref_col as the ref unit on that cluster; the fill is identified by its value col(s)
        return _fill_colid(r)
    return rc or r.get("primary_value_col") or ""


# ---------------------------------------------------------------- entries
class Entry:
    """One reviewable object before dedupe/resolution."""

    def __init__(self, group, kind, pid, rec, dirp, src, colid, order, country=""):
        self.group, self.kind, self.pid, self.rec = group, kind, pid, rec
        self.dir, self.src, self.colid, self.order = dirp, src, colid, order
        self.country = country     # the batch scope country of the dir (not CountriesOrAreas)
        self.also_in = []
        self.rec_csv = self.rec_owners = ""   # snapshots the dir was researched on (meta.scope)


def _dir_rank(d):
    """Primary-copy ordering: primary research before assembled packets, then newest
    (meta.generated, then run-dir name)."""
    gen = ""
    for fn in ("staged_resolutions.json", "staged_new.json"):
        f = Path(d) / fn
        if f.exists():
            try:
                gen = str(_read_json(f).get("meta", {}).get("generated", "") or "")
            except (OSError, ValueError):
                pass
            break
    assembled = staged_store._dir_mode(Path(d)) in staged_store._ASSEMBLED_MODES
    return (assembled, _neg(gen), _neg(Path(d).name))


class _neg(str):
    """str that sorts in reverse, so newest-first works inside one tuple key."""
    def __lt__(self, o): return str.__gt__(self, o)
    def __gt__(self, o): return str.__lt__(self, o)
    def __le__(self, o): return str.__ge__(self, o)
    def __ge__(self, o): return str.__le__(self, o)


def _ts(ts):
    """A record ts as seconds since the epoch (0 when it is missing or does not parse)."""
    try:
        return datetime.fromisoformat(str(ts)).timestamp()
    except (TypeError, ValueError):
        return 0.0


def _proposes_more(new, old):
    """True when the line `new` proposes something the decided line `old` did not: another value,
    or a ref `old` does not carry. Such a copy stays primary so its proposal is not hidden."""
    nv = {c: str(v).strip() for c, v in (_month_nums(new.rec.get("values")) or {}).items()}
    ov = {c: str(v).strip() for c, v in (_month_nums(old.rec.get("values")) or {}).items()}
    if any(v and ov.get(c, "") != v for c, v in nv.items()):
        return True
    return bool(set(new.rec.get("proposed_refs") or []) - set(old.rec.get("proposed_refs") or []))


def _load_dir(d, root, order0, country=""):
    """-> (entries, recorded_csvs, recorded_owner_csvs, skipped Counter by kind; a whole
    skipped recon dir counts once under "recon")."""
    d = Path(d)
    dirp = _rel(d, root)
    out, csvs, owners, skipped = [], [], [], Counter()
    if SKIP_RECON_DIRS and d.name.startswith("recon-"):
        skipped["recon"] += 1
        return out, csvs, owners, skipped
    order = order0
    f = d / "staged_resolutions.json"
    if f.exists():
        data = _read_json(f)
        meta = data.get("meta", {})
        sc = meta.get("scope") or {}
        csvs.append(sc.get("csv") or "")
        owners.append(sc.get("owners_csv") or "")
        recs = data.get("resolutions", [])
        _annotate_kept_refs(recs, d)          # stamps kept_current_refs for _ref_cell_text
        for r in recs:
            group, kind = classify(r)
            if group == SKIP:
                skipped[kind] += 1
                continue
            pid = r.get("project_id") or ""
            if not pid:
                pid, group, kind = SCOPE_PID, "item", "other"
            e = Entry(group, kind, pid, r, dirp, "resolutions", _colid(r, kind), order, country)
            e.rec_csv, e.rec_owners = sc.get("csv") or "", sc.get("owners_csv") or ""
            out.append(e)
            order += 1
    f = d / "staged_updates.json"
    if f.exists():
        data = _read_json(f)
        meta = data.get("meta", {})
        if meta.get("style_only"):
            # an owner-style store (scripts/stage_owner_style.py): one oo line per re-spelled cell,
            # grouped on the page by the CURRENT spelling (name cards); country-scoped update
            # stores are not read here (they reach the sheet through the handoff workbook)
            owners.append(meta.get("owners_csv") or "")
            for pid, row in (data.get("rows") or {}).items():
                for col, ch in (row.get("changes") or {}).items():
                    r = _style_record(pid, row, col, ch)
                    out.append(Entry("line", "oo", pid, r, dirp, "updates", f"oo:{col}:style", order, country))
                    order += 1
        else:
            skipped["updates"] += 1
    f = d / "duplicates.json"
    if f.exists():
        data = _read_json(f)
        sc = data.get("meta", {}).get("scope") or {}
        csvs.append(sc.get("csv") or "")
        owners.append(sc.get("owners_csv") or "")
        for pid, colid, r in duplicates.records(data):
            out.append(Entry("item", "dedupe", pid, r, dirp, "duplicates", colid, order, country))
            order += 1
    f = d / "staged_new.json"
    if f.exists():
        data = _read_json(f)
        sc = data.get("meta", {}).get("scope") or {}
        csvs.append(sc.get("csv") or "")
        for i, c in enumerate(data.get("candidates", [])):
            if c.get("applied"):
                skipped["new_row_applied"] += 1     # already on the sheet (scripts/append_new_rows.py)
                continue
            cls = c.get("class") or ""
            if cls == "matched_existing":
                # probably another name for a row GEM already tracks: an alias fill (convert_matched_to_alias.py),
                # never a new-row card -- a record the converter has not reached yet stays off the page
                skipped["matched_existing"] += 1
                continue
            slug = c.get("slug") or (c.get("name") or f"cand{i}").lower().replace(" ", "-")
            if cls == "monitor":
                group, kind = "item", "monitor"
            elif cls == "new_row":
                group, kind = "line", "new_row"
            else:
                group, kind = "item", "other"
            pid = c.get("matched_project_id") or c.get("project_id") or f"new:{slug}"
            out.append(Entry(group, kind, pid, c, dirp, "new", f"new:{slug}", order, country))
            order += 1
    f = d / "qc_flags.json"
    if f.exists():
        for fl in _read_json(f).get("flags", []):
            pid = fl.get("project_id") or SCOPE_PID
            cid = f"flag:{fl.get('check', '')}:{(fl.get('detail') or '')[:80]}"
            out.append(Entry("item", "flag", pid, fl, dirp, "flag", cid, order, country))
            order += 1
    f = d / "escalations.json"
    if f.exists():
        for i, e in enumerate(_read_json(f)):
            out.append(Entry("item", "escalation", SCOPE_PID, e, dirp, "escalation",
                             f"escalation:{(e.get('title') or str(i))[:120]}", order, country))
            order += 1
    return out, csvs, owners, skipped


def _style_record(pid, row, col, ch):
    """The line record for one owner-style cell of a style store (`rows[pid].changes[col]`), in the
    shape _line reads: an oo FILL/REFS_ADDED on the operators/owners tab whose `sheet_row` is already
    the OWNERS-tab row (`oo_sheet_row`), with NO ref_col -- a spelling carries no URL, so push.py
    writes the value cell alone -- and `style_only`, so push.py stamps LastUpdated only. A `clear`
    proposes the empty string (the page draws it as a clear; push.py empties the cell)."""
    clear = ch.get("action") == "clear"
    note = str(ch.get("evidence") or "")
    if clear:
        note = ("The cell is cleared. " + note).strip()
    return {"project_id": pid, "sheet_row": row.get("sheet_row"), "tab": OO_TAB, "oo_sheet_row": True,
            "pipeline_name": row.get("pipeline") or "", "segment_name": row.get("segment") or "",
            "countries": row.get("countries") or "", "fuel": row.get("fuel") or "",
            "class_in": "FILL", "class_out": "REFS_ADDED", "primary_value_col": col, "value_cols": [col],
            "values": {col: "" if clear else ch.get("new", "")}, "proposed_refs": [], "verifications": [],
            "tier": ch.get("tier") or "", "independent": False, "researcher_notes": note,
            "style_only": True, "name_group": ch.get("old", ""), "styled": ch.get("new", ""),
            "style_basis": ch.get("basis") or "", "entity_id": ch.get("entity_id") or "",
            "aliases": list(ch.get("aliases") or []), "action": "clear" if clear else "change"}


def _card_sort(p):
    name_card = p["pid"].startswith(NAME_PID)
    return (p["pid"] == SCOPE_PID, p["pid"].startswith("new:"), name_card,
            -len(p["lines"]) if name_card else 0,
            p["segments"][0]["sheet_row"] if p["segments"] else _NO_COL, p["pid"])


# ---------------------------------------------------------------- build
def build(dirs, country, commodity, snapshot=None, owners=None, data_dir=None,
          exclude_pids=(), root=None, dir_country=None, drop_done=False):
    """-> (dataset, stats). `dirs` are staging dir paths; `root` is the batches root
    (repo-relative dir labels are taken against root.parent). `country` is one name or a list;
    `dir_country` maps a resolved dir path to its country (default: every dir -> the first).
    `drop_done` drops the pipelines of countries with nothing left to decide (country_status)."""
    countries = [country] if isinstance(country, str) else list(country)
    dir_country = {Path(k).resolve(): v for k, v in (dir_country or {}).items()}
    root = Path(root or staged_store.BATCHES_ROOT)
    data_dir = Path(data_dir or ROOT / "data")
    exclude = set(exclude_pids)
    stats = {"dropped_na": 0, "not_in_snapshot": 0, "moved": 0, "status_covers": 0, "missing_cols": Counter(),
             "deduped": 0, "no_pid": 0, "excluded": 0, "cross_kind": 0, "line_over_item": 0, "warnings": [],
             "rivals": 0, "corroborations": 0, "wikidiff_skipped": 0,
             "routeqc_skipped": 0, "recon_skipped": 0, "updates_skipped": 0, "geo_missing": 0,
             "route_applied": 0, "route_disagree": 0}

    ordered = sorted((Path(d) for d in dirs), key=_dir_rank)   # primary copy first
    entries, rec_csv, rec_own = [], [], []
    for i, d in enumerate(ordered):
        sc = staged_store._dir_scope(d)
        if sc is not None and sc[1] != commodity.lower():
            stats["warnings"].append(f"{d.name}: scope {sc} != commodity {commodity}")
        es, c, o, skipped = _load_dir(d, root, i * 10 ** 7, dir_country.get(d.resolve(), countries[0]))
        entries += es
        rec_csv += c
        rec_own += o
        stats["wikidiff_skipped"] += skipped["wikidiff"]
        stats["routeqc_skipped"] += skipped["routeqc"]
        stats["recon_skipped"] += skipped["recon"]
        stats["updates_skipped"] += skipped["updates"]
        stats["new_row_applied"] = stats.get("new_row_applied", 0) + skipped["new_row_applied"]

    # A blank-note UNRESOLVED baseline is superseded by a line staged for the same cell in the
    # same dir (the workbook's `_resolve_superseded` rule): the seeded MISSING_REF placeholder
    # otherwise showed "SegmentCost unresolved" beside the accepted SegmentCost fill (P0760).
    def _cell(e):
        r = e.rec
        return (e.dir, e.pid, str(r.get("sheet_row", "")), r.get("ref_col") or "")
    line_cells = {_cell(e) for e in entries if e.group == "line"}
    n0 = len(entries)
    entries = [e for e in entries
               if not (e.kind == "unresolved" and not (e.rec.get("researcher_notes") or "").strip()
                       and _cell(e) in line_cells)]
    stats["superseded_baselines"] = n0 - len(entries)

    # A MISSING_REF "ref added" line and a FILL line for the same cell, with the same values and
    # the same proposed refs, are one proposal staged twice (P0282 Start 1978): keep the fill.
    def _twin_key(e):
        r = e.rec
        return (_cell(e), json.dumps(_month_nums(r.get("values")), sort_keys=True),
                tuple(sorted(r.get("proposed_refs") or [])))
    fill_twins = {_twin_key(e) for e in entries if e.group == "line" and e.kind == "fill"}
    n0 = len(entries)
    entries = [e for e in entries
               if not (e.group == "line" and e.kind == "ref" and _twin_key(e) in fill_twins)]
    stats["twin_refs"] = n0 - len(entries)

    recorded_snapshot = max((c for c in rec_csv if c), default="")   # what the staging dirs named
    snap_path = _pick_snapshot(commodity.lower(), rec_csv, data_dir, snapshot)
    snap = Snapshot(snap_path, 2)
    own_path = _pick_owners(rec_own, snap_path, data_dir)
    own = Snapshot(own_path, 1)

    # a duplicate concern about a pair staged on the duplicates tab is the same question asked twice
    dup_groups = [set(e.rec["drop_ids"] + e.rec["keep_ids"]) for e in entries if e.kind == "dedupe"]
    n0 = len(entries)
    entries = [e for e in entries if not (e.kind == "concern" and duplicates.covers(e.rec, e.pid, dup_groups))]
    stats["dup_concerns_covered"] = n0 - len(entries)
    for e in entries:
        if e.kind == "dedupe":
            duplicates.enrich(e.rec, snap)

    # ---- resolve rows, drop N/A / excluded, compute dedupe keys
    kept, seen_in_dir = [], Counter()
    for e in entries:
        if e.pid in exclude:
            stats["excluded"] += 1
            continue
        rec = e.rec
        sr_rec = rec.get("sheet_row")
        try:
            sr_rec = int(sr_rec) if sr_rec not in (None, "") else None
        except (TypeError, ValueError):
            sr_rec = None
        e.sheet_row, e.moved, e.in_snapshot, e.tracker_row = sr_rec, False, True, None
        if e.pid not in (SCOPE_PID,) and not e.pid.startswith("new:"):
            tr = snap.row(e.pid, sr_rec)
            orow = own.row(e.pid, sr_rec) if e.kind == "oo" else None
            if tr is not None and tr[1].get("Status", "").strip() == "N/A":
                stats["dropped_na"] += 1
                continue
            if e.kind == "oo":
                if orow is None:
                    e.in_snapshot = False
                elif rec.get("oo_sheet_row"):
                    # a style-store record names the OWNERS-tab row itself (a differing number IS
                    # drift there); its tracker row is whatever the tracker snapshot has
                    e.tracker_row, e.sheet_row, e.moved = (tr[0] if tr is not None else None), orow[0], orow[2]
                else:
                    # the record's sheet_row is the TRACKER row; the owners tab has its own
                    # row numbering, so a differing number is not drift
                    e.tracker_row, e.sheet_row, e.moved = sr_rec, orow[0], False
            elif tr is not None:
                e.sheet_row, e.moved = tr[0], tr[2]
            else:
                e.in_snapshot = False
            if not e.in_snapshot:
                stats["not_in_snapshot"] += 1
            if e.moved:
                stats["moved"] += 1
        # unique key within a dir
        base = (e.dir, e.pid, e.sheet_row, e.colid)
        seen_in_dir[base] += 1
        n = seen_in_dir[base]
        if n > 1:
            e.colid = f"{e.colid}#{(e.rec.get('class_in') or e.kind)}{n}"
        kept.append(e)

    # ---- dedupe across dirs (primary copy first in `kept`)
    # A copy a person already decided stays primary over an undecided newer copy of the same
    # unit (2026-10-19: the Russia wiki-recovery store, ranked first as the newest, folded 494
    # decided R1-R7 lines into also_in and their decisions no longer matched any key).
    # A decided copy that is not on the sheet yet (no push or backend-sync record after the call)
    # stays primary even when the newer copy proposes more, so the push still finds it; once it is
    # applied, a newer copy that proposes more takes over and asks for a fresh call.
    # A call carried to a new key when the row moved (`rekeyed_from`) is applied when the call it
    # was carried from has a push or backend-sync record after it (2026-11-03, P7833 4213 -> 4221:
    # the carried accepts read as never pushed and hid a newer proposal for the same cells).
    decided, pending = set(), set()
    for d in ordered:
        cb = store.calls(store.read_log(d))
        for key in cb:
            rec, mach = store.speaker(cb, key)
            if store.reviewed(rec):
                decided.add(key)
                if not mach and rec.get("rekeyed_from"):
                    mach = (cb.get(rec["rekeyed_from"]) or {}).get("machine")
                if not mach or _ts(mach.get("ts")) < _ts(rec.get("ts")):
                    pending.add(key)

    def _decided(e):
        return make_key(e.dir, e.pid, e.sheet_row, e.colid) in decided

    def _pending(e):
        return make_key(e.dir, e.pid, e.sheet_row, e.colid) in pending

    primary, by_key = [], {}
    for e in kept:
        k = (e.pid, e.sheet_row, e.colid)
        if k in by_key:
            p = by_key[k]
            if e.kind != p.kind:
                stats["cross_kind"] += 1
            if (_decided(e) and not _decided(p) and e.group == p.group
                    and (_pending(e) or not (p.group == "line" and _proposes_more(p, e)))):
                e.also_in = [p.dir] + [d for d in p.also_in if d != p.dir and d != e.dir]
                by_key[k] = e
                primary[primary.index(p)] = e
                stats["decided_kept"] = stats.get("decided_kept", 0) + 1
            elif _decided(e) and not _decided(p) and e.group == p.group:
                stats["decided_shadowed"] = stats.get("decided_shadowed", 0) + 1
                if e.dir != p.dir and e.dir not in p.also_in:
                    p.also_in.append(e.dir)
            elif e.group == "line" and p.group == "item":
                # a proposal must never be hidden behind a newer copy that only says
                # "unresolved"/"confirmed": the line wins, the item's dir goes to also_in
                e.also_in = [p.dir] + [d for d in p.also_in if d != p.dir]
                by_key[k] = e
                primary[primary.index(p)] = e
                stats["line_over_item"] += 1
            else:
                if e.dir != p.dir and e.dir not in p.also_in:
                    p.also_in.append(e.dir)
            stats["deduped"] += 1
            continue
        by_key[k] = e
        primary.append(e)

    research_snaps = _SnapCache(data_dir)
    worklists = _WorklistCache(root.parent)

    # ---- pipelines
    # scope-level items get one card per country when several countries share the dataset
    multi = len(countries) > 1
    label_country = {_rel(d, root): dir_country.get(Path(d).resolve(), countries[0]) for d in ordered}
    cards = {}
    for e in primary:
        ng = e.rec.get("name_group") if (e.group == "line" and e.rec.get("style_only")) else None
        if ng is not None:          # a style store: one NAME card per current spelling, tracker-wide
            ck = ("name", ng)
        elif e.kind == "dedupe":
            ck = ("dup", e.dir, e.rec["group"])
        else:
            ck = (e.pid, e.country) if (multi and e.pid == SCOPE_PID) else e.pid
        card = cards.get(ck)
        if card is None:
            cards[ck] = card = {"pid": (NAME_PID + ng) if ng is not None else (DUP_PID + e.rec["group"]) if e.kind == "dedupe" else e.pid, "entries": [], "name_group": ng}
        card["entries"].append(e)

    pipelines = []
    for card in cards.values():
        pid = card["pid"]
        dup = duplicates.card_fields(card["entries"], snap) if pid.startswith(DUP_PID) else None
        rows = dup["rows"] if dup else snap.by_pid.get(pid, [])
        first = rows[0][1] if rows and not dup else {}
        rec0 = card["entries"][0].rec
        name = (first.get("PipelineName") or rec0.get("pipeline_name") or rec0.get("name")
                or rec0.get("title") or "")
        if dup:
            name = dup["name"]
        if pid == SCOPE_PID:
            name = "Scope-level items (escalations, flags with no ProjectID)"
            if multi:
                name += f" \u2014 {card['entries'][0].country}"
        ng = card.get("name_group")
        name_card = None
        if ng is not None:
            ents = card["entries"]
            styled = sorted({e.rec.get("styled") or "" for e in ents if e.rec.get("action") != "clear"})
            name = f"{ng} \u2192 {', '.join(styled) if styled else '(cleared)'}"
            name_card = {"from": ng, "to": styled, "cells": len(ents), "pids": len({e.pid for e in ents}),
                         "clears": sum(1 for e in ents if e.rec.get("action") == "clear"),
                         "basis": sorted({e.rec.get("style_basis") or "" for e in ents} - {""}),
                         "entity_id": sorted({e.rec.get("entity_id") or "" for e in ents} - {""}),
                         "aliases": sorted({a for e in ents for a in (e.rec.get("aliases") or [])}),
                         "columns": sorted({e.rec.get("primary_value_col") or "" for e in ents} - {""})}
        segs = [] if ng is not None else [{"sheet_row": sr, "segment": r.get("SegmentName", "")}
                                          for sr, r in rows if r.get("Status", "").strip() != "N/A"]
        if not segs and ng is None:
            sr0 = next((e.sheet_row for e in card["entries"] if e.sheet_row), None)
            segs = [{"sheet_row": sr0, "segment": rec0.get("segment_name", "")}] if sr0 else []
        lines, items, recs, ents = [], [], {}, {}
        for e in card["entries"]:
            obj = _line(e, snap, own, stats, root=root) if e.group == "line" else _item(e)
            (lines if e.group == "line" else items).append(obj)
            recs[obj["key"]], ents[obj["key"]] = e.rec, e
        lines = _fold_status_covers(lines, recs, stats)
        echoes = {l["key"] for l in lines if echo_moved(l, ents[l["key"]], research_snaps, worklists)}
        if echoes:
            stats["value_moved"] = stats.get("value_moved", 0) + len(echoes)
            lines = [l for l in lines if l["key"] not in echoes]
        _attach_rivals(lines, items, stats)
        lines.sort(key=lambda l: (l["_sort"], l["key"]))
        for l in lines:
            del l["_sort"]
            l["basis"] = basis(l)
        items.sort(key=lambda i: (ITEM_KINDS.index(i["kind"]), i["key"]))
        card_out = {
            "pid": pid, "name": name, "segments": segs,
            "country": "" if name_card else (first.get("CountriesOrAreas", "") or rec0.get("countries", "")),
            "status": "" if name_card else first.get("Status", ""),
            "fuel": "" if name_card else _card_fuel(rows, card["entries"]),
            "wiki": "" if name_card else (first.get("Wiki", "") or rec0.get("wiki", "")),
            "scope_countries": sorted({e.country for e in card["entries"]}
                                      | {label_country.get(d, "") for e in card["entries"] for d in e.also_in}
                                      - {""}),
            "lines": lines, "items": items,
        }
        if pid.startswith("new:"):
            card_out["existing"] = _existing_by_name(snap, name, rec0)
        if dup:
            card_out.update({"dup": True, "dup_pids": dup["pids"], "country": dup["country"]})
        elif not name_card:   # a name card spans many ProjectIDs: its tags speak for its own cells only
            card_out["db_refs"] = _db_refs(snap, own, pid)
        if name_card:       # a name card spans both trackers (the owners tab is shared)
            card_out.update({"name_card": name_card, "commodity": "both"})
        pipelines.append(card_out)
    pipelines.sort(key=_card_sort)

    data = {
        "built": datetime.now(ZoneInfo("America/New_York")).isoformat(timespec="seconds"),
        "scope": {"country": ", ".join(countries), "countries": countries, "commodity": commodity,
                  "snapshot": snap_path.name if snap_path else "",
                  "recorded_snapshot": recorded_snapshot},
        "dirs": [_rel(d, root) for d in sorted(ordered)],
        "columns": snap.header,
        "pipelines": pipelines,
    }
    overlay_decisions(data, root)
    settle_countries(data, label_country, countries, stats, drop=drop_done)
    stats["owners_snapshot"] = own_path.name if own_path else ""
    return data, stats


def settle_countries(data, label_country, countries, stats, drop=False):
    """Set scope.country_status, and with `drop` remove the pipelines of the done countries (they
    stay listed there, marked hidden). publish.build_dataset calls it again after its own writes
    (a carried decision), so the status counts what the page will show. `label_country` maps a
    dir label to its country."""
    data["scope"]["country_status"] = cs = country_status(data, label_country, countries)
    if drop:
        done = {c["country"] for c in cs if c["done"]}
        keep = [p for p in data["pipelines"] if not set(p["scope_countries"] or countries[:1]) <= done]
        stats["done_dropped"] = len(data["pipelines"]) - len(keep)
        data["pipelines"] = keep
        for c in cs:
            c["hidden"] = c["done"]
    return cs


def country_status(data, label_country, countries):
    """Per batch country: lines / items and how many are still open. A line is open until a
    person decides it (machine records do not count), unless it has landed: the backend already
    holds it, or push.py wrote it (a `push` record). That is the page's `landed` rule (ext.js).
    An item is open until a person makes its call, except the info kinds nobody is asked about
    (confirmed). done = nothing open (a country with nothing to decide at all is done too)."""
    st = {c: {"country": c, "dirs": 0, "pipelines": 0, "lines": 0, "open_lines": 0,
              "items": 0, "open_items": 0, "done": False, "hidden": False} for c in countries}
    for c in label_country.values():
        st[c]["dirs"] += 1
    for p in data["pipelines"]:
        for c in p["scope_countries"]:
            st[c]["pipelines"] += 1
        for l in p["lines"]:
            s = st[label_country.get(l["dir"], countries[0])]
            s["lines"] += 1
            s["open_lines"] += not (l["reviewed"] or landed(l))
        for i in p["items"]:
            if i["kind"] in INFO_KINDS:
                continue
            s = st[label_country.get(i["dir"], countries[0])]
            s["items"] += 1
            s["open_items"] += not i["reviewed"]
    for s in st.values():
        s["done"] = not (s["open_lines"] or s["open_items"])
    return list(st.values())


LANDED_BY = ("push", "routes_repo", "apply_route_candidates")


def landed(line):
    """True when the line is already on the sheet: the backend holds it, push.py wrote it, or its route is in the routes repo with the sheet columns mapped (route_state.py)."""
    return bool(line.get("in_backend")) or (line.get("applied") or {}).get("by") in LANDED_BY


def overlay_decisions(data, root=None):
    """Lay each dir's review_log.jsonl over the dataset (store.overlay): every line carries
    decision / reviewed / decided_by / decided_at. `root` is the batches root (dir labels are
    relative to its parent). A rebuilt dataset therefore keeps every decision made so far."""
    base = Path(root).parent if root else ROOT
    return store.overlay(data, root=base)


# ---------------------------------------------------------------- line / item objects
_HELD_WHY = (   # first matching flag explains a held name, in words a reviewer can act on
    ("owner_qualifier", "A note such as affiliate or via is not part of a name. It usually means the "
                        "cell names a parent company, and Owner1 should hold the company that owns the "
                        "pipeline itself."),
    ("multi_owner", "The cell names more than one company, or an old and a new name for one. Each "
                    "owner goes in its own cell with its share, or keep only the company that holds the "
                    "pipeline now. Several operators in one cell is a call for a person."),
    ("slash", "A slash in a name usually joins two companies, or an old and a new name for one. Split "
              "it into Owner1 and Owner2 with their shares, or keep only the company that holds the "
              "pipeline now."),
    ("acronym_not_initials", "The short name in brackets does not match the initials of the full name. "
                             "Check which company is meant."),
)


def _held_note(held):
    """Plain-English reason, first in the notes, for a line whose names the styler holds."""
    out = ["Names not in the ownership team's style. Fix with suggest, or reject."]
    for c, v, st, fl in held:
        why = next((w for f, w in _HELD_WHY if f in fl),
                   "The styler's spelling is a near match to a known name, not a sure one.")
        fix = f" A styled spelling would be {st!r}." if st != v and not {"multi_owner", "slash"} & set(fl) else ""
        out.append(f"{c} {v!r}: {why}{fix}")
    return "\n".join(out)


def _line(e, snap, own, stats, root=None):
    r = e.rec
    kind = e.kind
    tier = r.get("tier") or ""
    base = {
        "key": make_key(e.dir, e.pid, e.sheet_row, e.colid),
        "kind": kind, "dir": e.dir, "also_in": e.also_in, "sheet_row": e.sheet_row,
        "sheet_row_moved": e.moved,
        "tier": tier, "independent": r.get("independent"),
        "link_live": r.get("link_live"), "source_language": r.get("source_language") or "",
        "class_in": r.get("class_in") or "", "class_out": r.get("class_out") or r.get("class") or "",
        "notes": r.get("researcher_notes") or "",
        "default": "accept" if tier == "high" else "hold",
        "decision": None, "reviewed": False,
        "pid": e.pid,       # the line's own ProjectID (a name card's lines span many; store/push read this)
    }
    if r.get("style_only"):
        base.update({"style_only": True, "pipeline_name": r.get("pipeline_name") or "",
                     "countries": r.get("countries") or "", "fuel": r.get("fuel") or "",
                     "name_group": r.get("name_group") or "", "style_basis": r.get("style_basis") or "",
                     "entity_id": r.get("entity_id") or "", "aliases": r.get("aliases") or [],
                     "action": r.get("action") or ""})
    if kind == "new_row":
        vals = _month_nums(r.get("values"))
        refs = r.get("refs") or {}
        base.update({
            "column": "", "ref_col": "", "value_cols": list(vals), "current": {}, "current_ref": "",
            "proposed_values": vals, "proposed_refs": refs,
            "ref_cell_text": {c: J(_listish(u)) for c, u in refs.items()},
            "verifications": r.get("verifications") or [], "in_backend": False,
            "name": r.get("name") or "", "slug": r.get("slug") or "",
            "matched_project_id": r.get("matched_project_id") or "",
            "class": r.get("class") or "",
            "_sort": 0,
        })
        base["ops"] = line_ops(base)
        base["severity"] = severity(base)
        return base

    oo = kind == "oo"
    tab = own if oo else snap
    srow = None
    for sr, row in tab.by_pid.get(e.pid, []):
        if sr == e.sheet_row:
            srow = row
    srow = srow or {}
    vals = _month_nums(r.get("values"))
    value_cols = list(r.get("value_cols") or []) if isinstance(r.get("value_cols"), list) else []
    for c in vals:
        if c not in value_cols:
            value_cols.append(c)
    ref_col = r.get("ref_col") or ""
    if ref_col.startswith("__"):
        ref_col = "Status [ref]" if ref_col == "__STATUS__" else ""
    primary = r.get("primary_value_col") or ""
    column = primary or (value_cols[0] if value_cols else "")
    for c in value_cols + ([ref_col] if ref_col else []):
        if tab.header and not _has_col(tab, c):
            stats["missing_cols"][("owners:" if oo else "") + c] += 1
    current = {c: _cell(srow, c) for c in value_cols}
    current_ref = srow.get(ref_col, "") if ref_col else ""
    refs = _listish(r.get("proposed_refs"))
    cell_text = _ref_cell_text(r) if (refs or r.get("class_out") == "REVERIFIED") else ""
    # in_backend: every proposed value already on the sheet AND every proposed URL already
    # in the current [ref] cell. A line with no proposed refs is judged on its values alone
    # (status STALE, a no-ref fill); a ref line with no proposed URL (REVERIFIED/DEAD_LINK/REF_*)
    # proposes nothing pasteable, so it is never "in backend".
    if kind in ("ref", "oo") and not vals and not refs:
        in_backend = False
    else:
        vals_ok = all((_same(_cell(srow, c), v) or _same_displayed(_cell(srow, c), v)) if v not in (None, "") else str(_cell(srow, c) or "").strip() == ""
                      for c, v in vals.items())
        refs_ok = all(u in current_ref for u in refs)
        in_backend = bool(srow) and vals_ok and refs_ok and (bool(vals) or bool(refs))
        if kind == "ref":
            in_backend = bool(srow) and bool(refs) and refs_ok
    base.update({
        "column": column, "ref_col": ref_col, "value_cols": value_cols, "current": current,
        "current_ref": current_ref, "proposed_values": vals, "proposed_refs": refs,
        "ref_cell_text": cell_text, "verifications": r.get("verifications") or [],
        "in_backend": in_backend, "tab": OO_TAB if oo else "tracker",
    })
    # a proposed value change with no proposed URL is not a suggestion anyone can check: low,
    # held (Baird 2026-10-09). Only value lines that have a [ref] pair and really differ.
    if (ref_col and not refs and vals and kind != "ref" and not in_backend
            and any(not _same(current.get(c), v) for c, v in vals.items() if v not in (None, ""))):
        base["tier"] = "low"
        base["default"] = "hold"
        base["no_ref_demoted"] = True
    # an owner or operator name the styler holds for a person (a stake note such as `(affiliate)`,
    # several owners in one cell, a judgment-flagged re-spelling) is low and held, with the reason
    # first in the notes; push.py refuses to write one (P7829 MVP, 2026-10-14). A style store's
    # lines are already decided name by name, so they are left alone.
    if not r.get("style_only") and not in_backend:
        held = entity_style.held_names({c: v for c, v in vals.items() if not _same(current.get(c), v)})
        if held:
            base["tier"] = "low"
            base["default"] = "hold"
            base["owner_style_held"] = [{"column": c, "value": v, "styled": st, "flags": fl}
                                        for c, v, st, fl in held]
            base["notes"] = _held_note(held) + "\n\n" + base["notes"]

    base["ops"] = line_ops(base)
    base["severity"] = severity(base)
    if oo:
        base["tracker_sheet_row"] = e.tracker_row
    sort_col = "Status" if r.get("ref_col") == "__STATUS__" else (
        "RouteAccuracy" if kind == "route" else (ref_col or column))
    if oo:
        base["_sort"] = _OO_OFFSET + own.col_idx.get(sort_col, _NO_COL - _OO_OFFSET)
    else:
        base["_sort"] = snap.col_idx.get(sort_col, _NO_COL)
    if r.get("ref_col") == "__STATUS__" or r.get("class_in") == "STATUS":
        pub = {_host(u) for u in refs}
        base.update({
            "current_status": r.get("current_status") or srow.get("Status", ""),
            "proposed_status": r.get("proposed_status") or vals.get("Status", ""),
            "verdict": r.get("verdict") or "", "evidence_date": r.get("evidence_date") or "",
            "staleness_rule": r.get("staleness_rule") or "",
            "publishers": len(pub),      # distinct hosts among proposed refs (rule 4: <2 = single source)
        })
    if kind == "route":
        base.update({k: r.get(k) for k in (
            "geometry_file", "length_km", "sheet_length_km", "length_ratio",
            "suggested_route_accuracy", "qc_passed")})
        base["current_route_accuracy"] = r.get("current_route_accuracy") or srow.get("RouteAccuracy", "")
        # map data (gem-review-app plan, "Geo"); `current` is the routes-repo file when it differs from the candidate
        gf = r.get("geometry_file")
        gpath = Path(root or staged_store.BATCHES_ROOT).parent / e.dir / gf if gf else None
        # already added? the routes-repo mirror + the snapshot row (route_state.py); the past applies left no marker
        js = route_state.judge(r, gpath, srow, "oil" if "-oil/" in e.dir + "/" else "gas") if gpath else None
        cur = paths.gem_route_path(r.get("project_id") or "", "oil" if "-oil/" in e.dir + "/" else "gas") \
            if js and js["state"] == "differs" else None
        base["geo"] = _route_geo(gpath, r, cur) if gpath else None
        if base["geo"] is None:
            stats["geo_missing"] += 1
        prov = route_provenance.describe(r, Path(root or staged_store.BATCHES_ROOT).parent / e.dir, ROOT) if e.dir else None
        if prov:
            base["provenance"] = prov
        if js:
            if js["applied"]:
                base["applied"] = base["detected_applied"] = js["applied"]
                stats["route_applied"] += 1
            if js["disagree"]:
                base["route_disagree"] = js["disagree"]
                base["default"] = "hold"
                stats["route_disagree"] += 1
    return base


_DISPLAY_TOLERANCE = 0.00005   # degrees, about 5 m


def _thin(line):
    """One line for the page's map: points within about 5 m of the drawn line are left out, so a page of
    detailed state-map routes stays under the 3 MB geometry limit. Display only, the geojson file is untouched."""
    if len(line) < 3:
        return line
    from shapely.geometry import LineString
    return [list(c) for c in LineString(line).simplify(_DISPLAY_TOLERANCE).coords]


def _geo_lines(path):
    """(features, points) of the line geometry in a geojson file: lines only, 5-decimal x/y (about 1 m), no z,
    no properties, thinned by _thin. ([], []) when the file is missing, unreadable or holds no line."""
    try:
        gj = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [], []
    t = gj.get("type") if isinstance(gj, dict) else None
    geoms = [f.get("geometry") for f in gj.get("features") or []] if t == "FeatureCollection" else \
        [gj.get("geometry")] if t == "Feature" else [gj]
    feats, pts = [], []
    for g in geoms:
        if not isinstance(g, dict) or g.get("type") not in ("LineString", "MultiLineString"):
            continue
        try:
            lines = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
            lines = [[[round(c[0], 5), round(c[1], 5)] for c in _thin([c[:2] for c in ln])] for ln in lines]
        except (KeyError, TypeError, IndexError):
            continue
        lines = [ln for ln in lines if ln]
        if not lines:
            continue
        pts += [c for ln in lines for c in ln]
        coords = lines[0] if g["type"] == "LineString" else lines
        feats.append({"type": "Feature", "properties": {}, "geometry": {"type": g["type"], "coordinates": coords}})
    return feats, pts


def _route_geo(path, rec, current_path=None):
    """Candidate route geometry for the page's map, or None when the candidate file holds no line.
    `current_path` is the routes-repo file the candidate would replace; its lines fill `current` and
    `current_length_km`, and the bbox covers both."""
    feats, pts = _geo_lines(path)
    if not feats:
        return None
    cur, cpts = _geo_lines(current_path) if current_path else ([], [])
    cur_km = None
    if cur:
        km = geodesic_km({"type": "MultiLineString", "coordinates": [
            ln for f in cur for ln in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "LineString"
                                       else f["geometry"]["coordinates"])]})
        cur_km = round(km, 1) if km else None
    xs, ys = [c[0] for c in pts + cpts], [c[1] for c in pts + cpts]
    return {"candidate": {"type": "FeatureCollection", "features": feats},
            "current": {"type": "FeatureCollection", "features": cur} if cur else None,
            "bbox": [min(xs), min(ys), max(xs), max(ys)], "length_km": rec.get("length_km"),
            "current_length_km": cur_km, "file": rec.get("geometry_file"),
            "start_name": rec.get("start_name") or "", "end_name": rec.get("end_name") or ""}


# ---------------------------------------------------------------- severity (Baird 2026-10-02)
# What a line does to the cells, lifted to the line level. `ops` are the value-cell operations the
# page's rows show (fill / change / clear), `refs` when URLs are added or re-verified, plus the
# kinds that are a decision in themselves (status / route / new_row). Severity reads the ops,
# never the kind: a fill-kind REFS_ADDED that proposes the sheet's own value (rule 4(e)
# "confirmed as recorded") only adds refs and is MINOR. A ref the checker could not read or that
# does not state the value, with no replacement URL, is not a line at all but a concern item
# (classify, _NO_FIX_VERDICTS): research never proposes removing a ref. A different ref for the
# SAME value is a minor refs line; refs for a NEW value are a major change line. A rival
# candidate on a ref-only line never promotes it. The [ref] cell is additive on push
# (push.ref_write) while the value stands, so a once-working URL the paste text leaves out is
# never a change the line makes.
_MAJOR_KINDS = ("status", "route", "new_row")


def line_ops(line):
    """Ordered, de-duplicated cell operations a line proposes."""
    ops = []
    if line.get("kind") in _MAJOR_KINDS:
        ops.append(line["kind"])
        if line["kind"] == "new_row":          # every cell is a fill; no existing cell to compare
            return ops
    cur = line.get("current") or {}
    for c, v in (line.get("proposed_values") or {}).items():
        was = str(cur.get(c) if cur.get(c) is not None else "").strip()
        if v in (None, ""):
            op = "clear" if was else None
        elif not was:
            op = "fill"
        elif not _same(was, v):
            op = "change"
        else:
            op = None
        if op and op not in ops:
            ops.append(op)
    cell = _urls(line.get("ref_cell_text") or "") or list(line.get("proposed_refs") or [])
    now = _urls(line.get("current_ref") or "")
    if any(u not in now for u in cell) or line.get("class_out") == "REVERIFIED":
        ops.append("refs")
    return ops


# A ref record that checked an EXISTING value (class_in HAS_REF / MISSING_REF) usually copies the
# sheet's value at research time into `values`: an echo, not a proposal. Once the sheet moves (a
# sibling fill or status line pushed), the echo reads as a change BACK to the old value -- P5905
# StartYear1 2027 -> 2026 after the 2026-10-02 push. Its refs backed the old value, so the line is
# dropped, never offered (2026-10-08). Only a value that matched the snapshot the dir was researched
# on is an echo: some ref records do carry a real proposal (an Operator filled on a blank cell, an
# owner re-spelled), and those stay. The dir's own worklist is read first: a snapshot re-pulled the
# same day overwrites the research-time file under the same name (P7992 Cost, 2026-12-25). Neither
# on disk -> not provably an echo, kept.
ECHO_CLASSES = ("HAS_REF", "MISSING_REF")


class _SnapCache:
    """Research-time snapshots by file name, loaded once each (None when not on disk)."""

    def __init__(self, data_dir):
        self.data_dir, self.cache = Path(data_dir), {}

    def get(self, name, header_idx):
        name = Path(name or "").name
        if name not in self.cache:
            p = self.data_dir / name
            self.cache[name] = Snapshot(p, header_idx) if name and p.exists() else None
        return self.cache[name]


class _WorklistCache:
    """The sheet values each staging dir's worklist recorded, {(pid, sheet_row, ref_col): values}."""

    def __init__(self, base):
        self.base, self.cache = Path(base), {}

    def get(self, dirp):
        if dirp not in self.cache:
            units = {}
            for name in ("worklist.json", "worklist_full.json"):      # the full list wins
                f = self.base / dirp / name
                if f.exists():
                    data = _read_json(f)
                    for u in (data.get("units") or []) if isinstance(data, dict) else []:
                        if isinstance(u.get("values"), dict):
                            units[(u.get("project_id"), str(u.get("sheet_row")), u.get("ref_col"))] = u["values"]
            self.cache[dirp] = units
        return self.cache[dirp]


def echo_moved(line, entry, snaps, worklists=None):
    """True for a ref-only line that echoes the value its dir was researched on, now off the sheet."""
    if line.get("kind") not in ("ref", "oo") or line.get("class_in") not in ECHO_CLASSES:
        return False
    if not any(o in ("fill", "change", "clear") for o in (line.get("ops") or line_ops(line))):
        return False
    vals = line.get("proposed_values") or {}
    rec = entry.rec
    seen = worklists.get(entry.dir).get((entry.pid, str(rec.get("sheet_row")), rec.get("ref_col"))) if worklists else None
    if seen and vals and all(c in seen and _same(seen[c], v) for c, v in vals.items()):
        return True
    oo = line.get("kind") == "oo"
    snap = snaps.get(entry.rec_owners if oo else entry.rec_csv, 1 if oo else 2)
    rows = snap.by_pid.get(entry.pid) if snap else None
    if not rows:
        return False
    was = rows[0][1]
    if not oo:
        was = next((r for sr, r in rows if sr == entry.rec.get("sheet_row")), was)
    return bool(vals) and all(c in was and _same(was[c], v) for c, v in vals.items())


def severity(line):
    """'major' when the line fills, clears or changes a value, is a status / route / new-row
    decision; 'minor' when the value stands and the line only adds or re-verifies references."""
    ops = line.get("ops")
    if ops is None:
        ops = line_ops(line)
    if any(o != "refs" for o in ops):
        return "major"
    return "minor"


# The backend cells a line's proposal is judged against. `basis` is their hash: a decision record
# carries the basis of the line as the reviewer saw it, so publish.py (drift) and push.py (stale)
# can tell when the sheet changed under a decision.
BASIS_FIELDS = ("current", "current_ref", "current_status", "current_route_accuracy")


def basis(line):
    """12 hex chars standing for the backend cells this line's proposal was judged against."""
    blob = json.dumps([line.get(f) for f in BASIS_FIELDS], sort_keys=True, ensure_ascii=True)
    return hashlib.sha1(blob.encode("ascii")).hexdigest()[:12]


def _norm(v):
    return str(v or "").strip().lower()


def _existing_by_name(snap, name, rec):
    """Sheet rows already carrying a new-pipeline candidate's name (PipelineName or an other
    English name), as [{pid, name, segment, same_segment, wiki, sheet_row}] so the card can link the
    existing pipeline and its wiki page. `same_segment` is False only when the candidate names a
    segment and the sheet row carries a different one: a new segment of a pipeline already on the
    sheet lists its siblings, which are not duplicates (Transwestern / Springerville Lateral,
    2026-12-19). The candidate's own Wiki value (if it staged one) is returned as `wiki_staged`."""
    vals = rec.get("values") or {}
    want = {_norm(name), _norm(vals.get("PipelineName"))} - {""}
    seg = _norm(vals.get("SegmentName"))
    found, seen = [], set()
    for sr, row in snap.rows:
        pid = row.get("ProjectID", "").strip()
        names = {_norm(row.get("PipelineName"))} | {_norm(x) for x in str(row.get("OtherEnglishNames") or "").split(",")}
        if pid and pid not in seen and want & (names - {""}):
            seen.add(pid)
            rseg = str(row.get("SegmentName") or "").strip()
            found.append({"pid": pid, "name": row.get("PipelineName", ""), "segment": rseg,
                          "same_segment": not seg or _norm(rseg) == seg,
                          "wiki": row.get("Wiki", ""), "sheet_row": sr})
    return {"matches": found, "segment": str(vals.get("SegmentName") or "").strip(),
            "wiki_staged": str(vals.get("Wiki") or "")}


def _fold_status_covers(lines, recs, stats):
    """One card per status call (Baird 2026-09-30): a status-review line and the refs-leg record
    that stages the SAME Status value onto `Status [ref]` are two staged records for one
    decision, so the ref record is folded into the status line instead of drawn as its own
    card. The status line gains `covers` (one entry per folded record: its key, dir, kind,
    classes, notes) and shows the union of both records' refs, composed the way the workbook
    composes two records on one cell (`extra_refs` -> _ref_cell_text). store.validate writes
    the status line's decision to every covered key in the same transaction, so each staged
    record still has its own decision record and the consumers need no change.

    Folded only when the partner AGREES: same row, tracker tab, `Status [ref]`, and a Status
    value equal to the proposed status. A ref record supporting the CURRENT status while the
    status leg proposes a change is contrary evidence and stays its own card."""
    status = {}
    for l in lines:
        if l["kind"] == "status" and _norm(l.get("proposed_status")):
            status.setdefault(l["sheet_row"], l)
    out = []
    for l in lines:
        s = status.get(l["sheet_row"])
        agrees = (s is not None and l is not s and l["kind"] in ("fill", "ref")
                  and l.get("ref_col") == "Status [ref]"
                  and _norm((l.get("proposed_values") or {}).get("Status")) == _norm(s["proposed_status"]))
        if not agrees:
            out.append(l)
            continue
        extra = [u for u in l.get("proposed_refs") or [] if u not in s["proposed_refs"]]
        if extra:
            s["proposed_refs"] = s["proposed_refs"] + extra
            s["ref_cell_text"] = _ref_cell_text(dict(recs[s["key"]], extra_refs=s["proposed_refs"]))
            s["publishers"] = len({_host(u) for u in s["proposed_refs"]})
        have = {v.get("url") for v in s["verifications"]}
        s["verifications"] = s["verifications"] + [v for v in l.get("verifications") or []
                                                   if v.get("url") not in have]
        s["in_backend"] = bool(s["in_backend"] and l["in_backend"])
        s.setdefault("covers", []).append({
            "key": l["key"], "dir": l["dir"], "kind": l["kind"], "sheet_row": l["sheet_row"],
            "ref_col": l.get("ref_col") or "", "class_in": l["class_in"], "class_out": l["class_out"],
            "tier": l["tier"], "independent": l["independent"], "notes": l["notes"],
            "verifications": [v for v in l.get("verifications") or [] if v.get("note")],
            "decision": None, "decided_by": None, "decided_at": None,
        })
        stats["status_covers"] += 1
    return out


def _cand(v):
    """One contested candidate as the bare string the contract asks for. A few subagents wrote
    {"sheet_value": ..., "corrected_value": ...} instead (P0231 SegmentLength: the dict was
    stringified, so the fill proposing its corrected_value was held as a conflict); the same unwrap
    rule as build_ref_workbook._contested_cols."""
    if isinstance(v, dict):
        for k in ("corrected_value", "proposed_value", "value"):
            if k in v:
                v = v[k]
                break
        else:
            v = ""
    if isinstance(v, (dict, list, tuple)):
        v = ""                                   # a nested shape names no value
    return "" if v is None else str(v).strip()


def _contested_map(raw):
    """A concern's `contested` field -> {column: candidate string} ("" = the current value is
    disputed with no candidate). A bare column list is tolerated; anything else is no map."""
    if isinstance(raw, dict):
        return {str(k).strip(): _cand(v) for k, v in raw.items() if str(k).strip()}
    if isinstance(raw, (list, tuple)):
        return {str(k).strip(): "" for k in raw if str(k).strip()}
    return {}


def _item(e):
    r = e.rec
    obj = {k: v for k, v in r.items() if v not in ("", None, [], {}, False)}
    obj.pop("project_id", None)
    obj.pop("qc_log", None)          # the merge's own messages
    if e.kind == "concern" and e.colid.startswith("ref-check:"):
        obj["concern_type"] = "ref_unverified"
        obj.setdefault("recommendation", _REF_CHECK_TEXT.get(r.get("class_out"), ""))
    obj.update({
        "key": make_key(e.dir, e.pid, e.sheet_row, e.colid),
        "kind": e.kind, "dir": e.dir, "also_in": e.also_in, "sheet_row": e.sheet_row,
        "sheet_row_moved": e.moved,
        "contested": _contested_map(r.get("contested")),
        "default": None, "call": None, "reviewed": False,
    })
    return obj


_CONCERN_BODY = ("recommendation", "action", "detail", "summary", "researcher_notes", "staged_note")


def _card_fuel(rows, entries):
    """The Fuel values a card's sheet rows carry, or a new row's proposed one: the page's fuel filter sorts liquids by it
    (trackers/pipelines/web/ext.js liquidGroups). "" when nothing states a fuel."""
    vals = [r.get("Fuel") for _, r in rows]
    if not any(vals):
        vals = [(e.rec.get("values") or {}).get("Fuel") or e.rec.get("fuel") for e in entries
                if isinstance(e.rec.get("values") or {}, dict)]
    return ", ".join(dict.fromkeys(str(v).strip() for v in vals if v and str(v).strip()))


def _concern_text(it):
    for k in _CONCERN_BODY:
        v = it.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def rival_value(cols):
    """The suggested_value an accepted candidate records: the bare candidate for one column,
    `Col=val; Col2=val2` for several."""
    if len(cols) == 1:
        return next(iter(cols.values()))
    return "; ".join(f"{c}={v}" for c, v in cols.items())


def _attach_rivals(lines, items, stats):
    """Fold a validity concern's candidate value onto the line it competes with (Baird
    2026-10-01, replacing the contested LOCK that held such lines until the concern had a call).
    For every open-or-not concern with a non-blank candidate on a column C, and every line on
    this pipeline that proposes a value on C, the line gains a `rivals` entry
    {key, cols: {C: candidate} where the candidate differs from the proposal, agrees: [columns
    where it is the same value], value: rival_value(cols), concern_type, text, refs} and the
    concern gains `rival_lines` [line keys]. A differing candidate is a second proposal the
    reviewer decides between on the line (accept proposed / accept candidate); an agreeing one is
    corroboration (a chip), except for a concern about the row's identity (duplicate, existence):
    accepting a value does not answer it, so it stays open (Baird 2026-12-30, P2583). A concern with blank candidates only, or on columns no line proposes,
    attaches to nothing here: it is the inline contested note and an Items-tab call, as before.
    An Owner<N>/Operator candidate the styler holds for a person (several owners in one cell, a
    slash between two names: Baird 2026-10-16, P6584 `TC Offshore / Kinetica Deepwater Express`;
    also a near-match spelling or a prose candidate) is never offered as a one-click rival:
    push.py would refuse it anyway. It stays on the concern as `held_candidates` {column: reason}
    and the Items-tab call, and the reviewer enters the right value with suggest: two owners, the
    accurate one, or the team's spelling."""
    concerns = [it for it in items if it.get("kind") == "concern"
                and any(str(v).strip() for v in (it.get("contested") or {}).values())]
    for it in concerns:
        cont = {c: str(v).strip() for c, v in it["contested"].items() if str(v).strip()}
        held = entity_style.held_names({c: v for c, v in cont.items()})
        if held:
            it["held_candidates"] = {c: _held_note([(c, v, st, fl)]).split("\n", 1)[1] for c, v, st, fl in held}
            for c, *_ in held:
                cont.pop(c, None)
            stats["held_candidates"] = stats.get("held_candidates", 0) + len(held)
        for l in lines:
            differs, agrees = {}, []
            for c in sorted(store.line_cols(l) & set(cont)):
                pv = store.proposed_on(l, c)
                if pv == "":
                    continue            # the line proposes nothing on C: no second proposal to weigh
                (agrees.append(c) if pv == cont[c] else differs.__setitem__(c, cont[c]))
            if asks_identity(it):
                agrees = []             # accepting a value never closes a duplicate or existence concern
            if not differs and not agrees:
                continue
            l.setdefault("rivals", []).append({
                "key": it["key"], "cols": differs, "agrees": agrees,
                "value": rival_value(differs) if differs else "",
                "concern_type": it.get("concern_type") or "", "text": _concern_text(it),
                "refs": [u for u in (it.get("proposed_refs") or it.get("refs") or []) if isinstance(u, str)],
            })
            it.setdefault("rival_lines", []).append(l["key"])
            stats["rivals" if differs else "corroborations"] += 1


# ---------------------------------------------------------------- CLI
def summary(data, stats):
    lines, items = Counter(), Counter()
    inb = 0
    for p in data["pipelines"]:
        for l in p["lines"]:
            lines[l["kind"]] += 1
            inb += bool(l["in_backend"])
        for i in p["items"]:
            items[i["kind"]] += 1
    per = Counter(c for p in data["pipelines"] for c in p.get("scope_countries", []))
    cs = {c["country"]: c for c in data["scope"].get("country_status", [])}

    def _c(c):
        s = cs.get(c)
        if not s:
            return f"{c} ({per[c]} pipelines)"
        if s["hidden"]:
            return f"{c} (all decided -- hidden)"
        return f"{c} ({per[c]} pipelines, open {s['open_lines']}/{s['lines']} lines {s['open_items']}/{s['items']} items)"
    out = [f"countries: " + ", ".join(_c(c) for c in data["scope"].get("countries", [])),
           f"dirs: {len(data['dirs'])}  ({', '.join(Path(d).name for d in data['dirs'])})",
           f"snapshot: {data['scope']['snapshot']} (staging named {data['scope']['recorded_snapshot'] or 'none'})   owners: {stats.get('owners_snapshot', '')}",
           f"pipelines: {len(data['pipelines'])}",
           f"lines: {sum(lines.values())}  " + ", ".join(f"{k}={lines[k]}" for k in LINE_KINDS if lines[k]),
           f"items: {sum(items.values())}  " + ", ".join(f"{k}={items[k]}" for k in ITEM_KINDS if items[k]),
           f"dropped N/A records: {stats['dropped_na']}   in_backend lines: {inb}   "
           f"Status [ref] records folded into their status line: {stats['status_covers']}   "
           f"concern candidates folded onto lines as rivals: {stats['rivals']} (corroborating: {stats['corroborations']})",
           f"deduped copies folded into also_in: {stats['deduped']} (cross-kind {stats['cross_kind']}, line kept over item {stats['line_over_item']}, decided copy kept {stats.get('decided_kept', 0)}, applied decision behind a newer proposal {stats.get('decided_shadowed', 0)})   "
           f"sheet_row moved: {stats['moved']}   not in snapshot: {stats['not_in_snapshot']}"]
    if stats.get("wikidiff_skipped"):
        out.append(f"sheet-vs-wiki diff records left out (not review-app items): {stats['wikidiff_skipped']}")
    if stats.get("routeqc_skipped"):
        out.append(f"route-QC records left out for now: {stats['routeqc_skipped']}")
    if stats.get("recon_skipped"):
        out.append(f"recon staging dirs left out for now: {stats['recon_skipped']}")
    if stats.get("updates_skipped"):
        out.append(f"country-scoped update stores left out (handoff workbook only): {stats['updates_skipped']}")
    if stats.get("route_applied") or stats.get("route_disagree"):
        out.append(f"route lines already added: {stats.get('route_applied', 0)}   "
                   f"route lines where the routes repo and the sheet disagree (held): {stats.get('route_disagree', 0)}")
    if stats.get("held_candidates"):
        out.append(f"owner/operator concern candidates the styler holds for a person, not offered as rivals: {stats['held_candidates']}")
    if stats.get("value_moved"):
        out.append(f"ref-only lines dropped, the value they checked has since changed on the sheet: {stats['value_moved']}")
    if stats.get("done_dropped"):
        out.append(f"pipelines of all-decided countries dropped: {stats['done_dropped']} (--include-done keeps them)")
    if stats["excluded"]:
        out.append(f"excluded by --exclude-pids: {stats['excluded']}")
    if stats["missing_cols"]:
        out.append(f"columns missing from snapshot: {dict(stats['missing_cols'])}")
    out += [f"WARN {w}" for w in stats["warnings"]]
    return "\n".join(out)


def _country_dirs(countries, commodity, root, explicit=None):
    """-> (dirs, {resolved dir: country}). Discovery runs per country; explicit --dirs are
    assigned by their store scope (or scope-dir name), else to the first country."""
    found = {}
    for c in countries:
        if c == TRACKER_WIDE:       # the tracker-wide scope: unscoped style stores, any commodity
            for d in staged_store.trackerwide_dirs(root):
                found.setdefault(Path(d).resolve(), c)
            continue
        for d in staged_store.discover_staging_dirs(c, commodity, root=root, include_assembled=True):
            found.setdefault(Path(d).resolve(), c)
    if not explicit:
        return [Path(d) for d in found], found
    dirs, out = [Path(d) for d in explicit], {}
    for d in dirs:
        r = d.resolve()
        c = found.get(r)
        if c is None:
            c = next((c for c in countries if c != TRACKER_WIDE
                      and d.parent.parent.name == staged_store.scope_dirname(c, commodity)), countries[0])
            if len(countries) > 1 and r not in found:
                print(f"WARN {d.name}: no country match, assigned to {c}", file=sys.stderr)
        out[r] = c
    return dirs, out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--country", action="append", default=None,
                    help="repeat (or comma-separate) for a multi-country dataset; "
                         "omit for the review-app batch (batches/review-app/manifest.json)")
    ap.add_argument("--commodity", choices=["gas", "oil"], default=None,
                    help="required with --country; default gas for the review-app batch")
    ap.add_argument("--include-done", action="store_true",
                    help="review-app batch: keep countries with nothing left to decide")
    ap.add_argument("--manifest", default=None, help="review-app batch manifest (default batches/review-app/manifest.json)")
    ap.add_argument("--dirs", nargs="*", default=None, help="explicit staging dirs (skips discovery)")
    ap.add_argument("--exclude-pids", default="", help="comma-separated ProjectIDs to drop")
    ap.add_argument("--snapshot", default=None, help="tracker snapshot CSV (default: the newest data/ snapshot)")
    ap.add_argument("--owners", default=None, help="owners snapshot CSV (default: same stamp as the tracker snapshot, else newest)")
    ap.add_argument("--batches-root", default=None, help="batches root (default: repo batches/)")
    ap.add_argument("--data-dir", default=None, help="snapshot dir (default: repo data/)")
    ap.add_argument("--out", default=None, help="default: work/review_data.json")
    a = ap.parse_args(argv)
    root = Path(a.batches_root) if a.batches_root else staged_store.BATCHES_ROOT
    batch = not a.country
    if batch:
        a.commodity = a.commodity or "gas"
        countries = scopes.included(a.commodity, a.manifest)
        if not countries:
            sys.exit(f"the review-app batch includes no {a.commodity} countries: "
                     "python review_app/scopes.py set --country C --commodity c yes")
    else:
        if not a.commodity:
            ap.error("--commodity is required with --country")
        countries = list(dict.fromkeys(c.strip() for cs in a.country for c in cs.split(",") if c.strip()))
    dirs, dir_country = _country_dirs(countries, a.commodity, root, a.dirs)
    if batch:   # an included country with no staging dir left (archived) has nothing to show
        have = set(dir_country.values())
        countries = [c for c in countries if c in have]
    if not dirs:
        sys.exit(f"no staging dirs found for {', '.join(countries)} {a.commodity}")
    data, stats = build(dirs, countries, a.commodity, snapshot=a.snapshot, owners=a.owners,
                        data_dir=a.data_dir, exclude_pids=[p for p in a.exclude_pids.split(",") if p],
                        root=root, dir_country=dir_country, drop_done=batch and not a.include_done)
    data["scope"]["batch"] = batch
    out = Path(a.out) if a.out else paths.work_dir() / "review_data.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print(summary(data, stats), file=sys.stderr)
    print(f"wrote {out} ({out.stat().st_size:,} bytes)", file=sys.stderr)
    return data


if __name__ == "__main__":
    main()
