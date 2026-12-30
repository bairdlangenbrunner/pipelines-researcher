"""
Push a person's CLICKED ACCEPTS from the review app to the live backend sheet (phase 1b).

    python review_app/push.py                # PLAN only (reads the live sheet, gws-gem; writes a plan file)
    python review_app/push.py --apply PLAN   # write exactly that plan (gws-gem-write): ASK BAIRD FIRST, every run
    python review_app/push.py --country "United States"   # PLAN only one country's accepts
    python review_app/push.py --include-stale  # also plan lines whose backend cells changed since they were decided

This is THE ONLY route from an accepted suggestion to the backend sheet, whichever door the decision
came through (loopback server, served Google page, `ledger.py decide` from a chat): the decisions
are read from the staging-dir sidecars, which mirror the Google decision store (run pull.py first).

Rules (CLAUDE.md "Hard requirements"; docs/plans/2026-09-30_review-app.md §5):
  * only lines a PERSON accepted OR SUGGESTED (kinds ref | fill | status | oo); machine records never push.
    A rival suggest (a concern's candidate taken) writes the concern's candidate cells, backed by the concern's refs. A SUGGEST (Baird 2026-10-02) writes the reviewer's own value instead of the proposal, to the one
    cell it names: `Column=value; Column2=value2` names cells outright; a bare value goes to the line's
    only proposed column (fill | oo), to Status (status), or -- if it is all URLs -- onto the `[ref]` cell
    (ref). Any other bare value is skipped as ambiguous (a ref line proposes many columns), never
    guessed. The line's proposed refs back the suggested value (the reviewer judged that line). Writing a state / prefecture / country
    cell next to a non-blank, unwritten location cell of the same Start/End group raises a CONCERN:
    printed with the plan and, on apply, appended to notes/push_concerns.csv
  * a `[ref]` cell is ADDITIVE (Baird 2026-10-01): the cell's live text is kept verbatim and each
    proposed URL not already in it is appended, comma-separated. A proposal never replaces or
    drops a URL that is already there (staged `kept_current_refs`/"superseded" notes do not matter)
  * a CLEAR (a blank proposed value over a filled cell, kind fill | status | oo -- never ref) writes ""
    to that one cell (RAW); the backup CSV holds the before text. Its `[ref]` is cleared with it (no
    orphan ref) unless a value of the same cluster stays. A value CHANGED to a different one likewise
    replaces its `[ref]` with the proposed refs (the old ones supported the old value; none proposed =
    skipped). `[ref]` is additive ONLY while the value it supports stays the same
  * every value a line writes is backed in ITS OWN cluster's `[ref]`, by the same rules: a status change
    that moves StartYear1 / ConstructionYear / CancelledYear writes Start / Construction / Cancelled
    [ref] too, not only Status [ref] (P0241, 2026-10-16)
  * a fill writes its value(s) and its `[ref]` together, or neither (no orphan refs); a non-blank
    differing value cell is OVERWRITTEN: accept is the authorization (Baird 2026-10-01) -- the
    stale check guards it, the backup CSV keeps the old text; several lines on one cell merge, two lines wanting different values abort
  * rows are re-located by ProjectID on the LIVE tab (never trust a recorded sheet_row); route
    columns, new rows and `=`-prefixed cells are out of scope
  * a line this script already wrote (its `push` record is newer than the person's call -> the
    overlay's `applied.by == "push"`) is skipped as "already pushed"; the person's accept keeps
    speaking for it (store.speaker), a push record never undecides a line. A plan entry whose
    `before` is a non-blank value (not a `[ref]`) carries `replaces: true` -- the page and `show()`
    flag it so the reviewer sees which accepts overwrite a value
  * STALE (Baird 2026-10-01): a line whose backend cells (review_data.BASIS_FIELDS: the current
    values, `[ref]` text, Status) differ on the LIVE tab from what the reviewer saw when deciding --
    the record's `basis` no longer matches, or the sheet moved since the snapshot -- is skipped with
    "stale: <what changed>" and listed in the plan's `stale`; the decision still stands in the ledger
    and the workbook. --include-stale pushes them anyway (the conflict rules above still apply), with
    two exceptions it never overrides (2026-10-16, after an --include-stale run put 20 superseded
    cells back on 18 rows):
      - an accepted REF line never changes a value (a person's suggest or rival pick still can). Its
        proposed values are the value the ref backs; if the
        live cell holds a different non-blank value, the line is skipped ("ref backs X, sheet now
        says Y"). A blank value cell is still filled with it (value and ref go together).
      - an older decision never beats a newer push. If a cell the line would write holds the value a
        LATER push.py run wrote (its notes/sheet-write-*-review-app-push*.csv backup is newer than the
        person's call on this line), the line is skipped as superseded. This also catches a line whose
        push record was left on an old row key when the row moved (P3170, 1670 -> 2212).
  * OWNER STYLE GUARD (Baird 2026-10-05): an Owner<N> / Operator value about to be written is run through
    scripts/entity_style.py; if the styler would re-spell it AND the policy allows adopting that spelling
    with no person looking (entity_style.adoptable: exact gazetteer hit, confirmed alias, ruling, or a
    rules result with only mechanical flags), the plan is REFUSED and the cells listed -- restyle the
    staged record (scripts/restyle_staged_owners.py) and re-plan. --allow-unstyled writes them anyway.
    The guard checks; it never rewrites a value the reviewer accepted. The 2026-10-02 pushes wrote 113
    unstyled operator/owner cells before this existed (docs/plans/2026-10-05_owner-style-normalization.md).
    It also REFUSES a value the styler holds for a person (entity_style.needs_person: a stake note such
    as `(affiliate)` or `(via ...)`, several owners in one cell, a judgment-flagged re-spelling); before
    2026-10-14 those passed silently (P7829 MVP). Fix the line with a suggest, or rule on the name in
    data/owner_rulings.json, and re-plan. An Operator cell may hold several operators separated by `; `
    when each one is already in style (Baird 2026-10-22, P5585): there is no Operator2 column. A list with
    a slash, or with any name the styler would re-spell, is still refused. Owner cells keep one company each,
    even when the list is a ruled spelling (the ruling was made for an Operator cell; entity_style.owner_list).
  * NO LINKS IN NAME COLUMNS (Baird 2026-12-30): a plan that would write a URL into a name column
    (LINK_FREE_COLS, Owner<N>, Operator) is REFUSED and the cells listed, and --apply refuses such a plan
    file before it writes anything. No flag overrides it. The usual cause is a staged record whose `ref_col`
    is the name column itself: leave `ref_col` blank on those (P2687 and P2694, 2026-12-24, got two SEC
    links in OtherEnglishNames instead of the name). --hold leaves the line out so the rest can go.
  * STYLE-ONLY lines (Baird 2026-10-05): a line flagged `style_only` (an owner-style batch: the entity is
    unchanged, only its spelling moves) stamps LastUpdated but leaves Researcher as it is -- the person
    who researched the ownership keeps the credit. A row with any non-style-only line is stamped in full
  * apply: FORMULA pre-read (abort on any formula cell / changed cell), before/after backup CSV in
    notes/, valueInputOption RAW with cell-scoped ranges, re-read verify, `push` machine records
    written to the Google decision store (review_app/ledger.py, origin 'push') and into each line's
    staging dir log so the lines show as applied everywhere.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for p in (HERE, ROOT / "scripts"):
    sys.path.insert(0, str(p))

import ledger  # noqa: E402
import pull  # noqa: E402
import review_data  # noqa: E402
import scopes  # noqa: E402
import staged_store  # noqa: E402
import store  # noqa: E402
from trackers.pipelines.config import parse_key  # noqa: E402  (store puts ../gem-review-app on sys.path)
from apply_route_candidates import SHEET_ID, a1, gws  # noqa: E402
import entity_style  # noqa: E402
import ref_recheck  # noqa: E402
from months import MONTHS, month_number  # noqa: E402,F401  (scripts import month_number from here)

NAME_COL = re.compile(r"Owner\d+|Operator")

ET = ZoneInfo("America/New_York")
TABS = {("tracker", "gas"): ("Gas pipelines", 2), ("tracker", "oil"): ("Liquid pipelines", 2)}
OO_TITLE, OO_HEADER = "Pipeline operators/owners", 1
PUSH_KINDS = {"ref", "fill", "status", "oo"}
NUM = re.compile(r"^-?\d+(\.\d+)?$")
PCT = re.compile(r"^-?\d+(\.\d+)?%$")
GROUPED = re.compile(r"^-?\d{1,3}(,\d{3})+(\.\d+)?$")   # '350,000.00': a staged figure with thousands separators
AGENT = "CB"            # the agent's own initials; REPLACES the Researcher cell, never appended (Baird 2026-10-02)


def stamp_values():
    """{Researcher: 'CB', LastUpdated: today's date serial}. LastUpdated holds date serials (a number
    under a date format), so a RAW integer keeps the cell's format; a text date would not."""
    today = datetime.now(ET).date()
    return {"Researcher": AGENT, "LastUpdated": (today - date(1899, 12, 30)).days}


def stamp_cells(rows, tabs, cells, style_only_rows=()):
    """Add the Researcher + LastUpdated cells for every (tab key, row) a push writes (Baird 2026-10-02:
    any row-specific sheet write also stamps its row, on every tab that has the columns). `cells`
    is the plan's {(tab, row, col): {...}} map; a stamp already equal to the live cell is not a write.
    A row in `style_only_rows` (every line on it is a spelling-only owner-style line) gets LastUpdated
    alone: Researcher stays with the person who did the ownership research (Baird 2026-10-05)."""
    for tname, row, pid in sorted(rows):
        tab = tabs[tname]
        for c, v in stamp_values().items():
            if c == "Researcher" and (tname, row, pid) in style_only_rows:
                continue
            if c not in tab.col:
                sys.exit(f"ABORT: {tab.title} has no {c} column to stamp")
            k = (tname, row, c)
            if k not in cells and not same_value(tab.cell(row, c), v):
                cells[k] = {"before": tab.cell(row, c), "after": v, "pid": pid, "lines": []}


def read_tab(title, render="FORMULA"):
    body = gws("gws-gem", "get", "--params", json.dumps({
        "spreadsheetId": SHEET_ID, "range": f"'{title}'", "valueRenderOption": render,
        "majorDimension": "ROWS"}))
    return body.get("values") or []


class Tab:
    def __init__(self, title, header_idx):
        self.title, self.header_idx = title, header_idx
        self.rows = read_tab(title)
        self.header = self.rows[header_idx]
        self.col = {}
        for i, c in enumerate(self.header):
            self.col.setdefault(c, i)
        pid = self.col["ProjectID"]
        self.by_pid = {}
        for i, r in enumerate(self.rows):
            if i > header_idx and len(r) > pid and r[pid].strip():
                self.by_pid.setdefault(r[pid].strip(), []).append(i + 1)      # 1-based sheet row

    def clusters(self):
        """{[ref] column: its value columns} for this tab's header (scripts/ref_pairs.py)."""
        if not hasattr(self, "_clusters"):
            import ref_pairs
            self._clusters = {p["ref_col"]: list(p["value_cols"]) for p in ref_pairs.discover_ref_pairs(self.header)
                              if p.get("ref_col") and p.get("value_cols")}
        return self._clusters

    def ref_of(self, col):
        """The [ref] column whose cluster holds `col`, or None."""
        for rc, vcs in self.clusters().items():
            if col in vcs:
                return rc
        return None

    def cell(self, row, col):
        r = self.rows[row - 1]
        i = self.col[col]
        return r[i] if i < len(r) else ""

    def locate(self, pid, want):
        rows = self.by_pid.get(pid, [])
        if str(want) in {str(x) for x in rows}:
            return int(want)
        return rows[0] if len(rows) == 1 else None


# name columns with no [ref] of their own: an alias fill's pages are appended to Status [ref]
# (Baird 2026-10-16), so a changed alias never counts as a changed value there
ALIAS_COLS = {"OtherEnglishNames", "OtherLanguagePrimaryPipelineName",
              "OtherLanguageAlternativePipelineNames", "OtherLanguageSegmentName"}

# columns that hold a name and never a link (Owner<N> / Operator are matched by NAME_COL)
LINK_FREE_COLS = ALIAS_COLS | {"PipelineName", "SegmentName", "PipelineNetworkGrouping", "PipelineNetworkContainer"}
LINK = re.compile(r"https?://|\bwww\.", re.I)


def links_in_names(cells):
    """The (column, value) pairs that would put a link in a name column."""
    return [(c, str(v)) for c, v in cells
            if (c in LINK_FREE_COLS or NAME_COL.fullmatch(str(c))) and LINK.search(str(v or ""))]


# a reviewer's suggestion sometimes repeats the cell name before a URL (`URL1, Owner [ref]=URL2`),
# and until 2026-10-20 that label went to the sheet as part of the cell text (P1783, P2322, P3365,
# P4149, P0756)
_REF_LABEL = r"(?:[A-Za-z0-9/ ]+?\[ref\]\s*=\s*)?"


def split_urls(text):
    """The URLs in a `[ref]` cell. Splits only at a comma or semicolon that starts the next URL: a
    text fragment (`#:~:text=...existing,Waha...`) holds commas of its own, and splitting on every
    comma wrote `existing, Waha` back into P7862's cells (2026-10-18). A `Col [ref]=` label in front
    of a URL is dropped."""
    parts = re.split(r"[,;]\s*(?=" + _REF_LABEL + r"https?://)", str(text or ""))
    return [re.sub("^" + _REF_LABEL, "", u.strip()) for u in parts if u.strip()]


def add_refs(current, urls):
    """The live cell text kept verbatim, with the missing URLs appended. A `Col [ref]=` label an
    earlier push left in the cell is cleaned out on the way."""
    if re.search(r"\[ref\]\s*=", current):
        current = ", ".join(split_urls(current))
    new = [u for u in dict.fromkeys(urls) if u not in current]
    if not new:
        return current, new
    head = current.strip().rstrip(",;").strip()
    return (", ".join([head] + new) if head else ", ".join(new)), new


def ref_write(cur_ref, proposed, cleared, changed, remaining):
    """The text a line writes to its `[ref]` cell, or None for no write, or ("skip", why).
    Additive only while the value the refs support stays put (Baird 2026-10-01): a value that is
    CLEARED takes its refs with it (when no value of the cell's cluster remains), and a value that is
    CHANGED to a different one takes its refs with it -- the old refs supported the old value -- so the
    proposed refs replace them (none proposed = skip, no orphan value). Otherwise: append."""
    if changed:
        if not proposed:
            return ("skip", "value changes but no proposed refs (the old refs supported the old value)")
        text = ", ".join(dict.fromkeys(u.strip() for u in proposed if u.strip()))
        return text if text != cur_ref.strip() else None
    if cleared:
        return "" if (not remaining and cur_ref.strip()) else None
    text, new = add_refs(cur_ref, proposed)
    return text if new else None


def respelling(col, cur, v):
    """True when an Owner<N>/Operator change only re-spells the same company (`BOTAS` -> `BOTAS AS`,
    `Transco` -> its ruled full name): the old refs still name it, so they stay and new ones append.
    P2227's 2026-10-20 plan would have dropped its botas.gov.tr ref over a legal-form suffix."""
    if not NAME_COL.fullmatch(str(col)):
        return False
    a, b = entity_style.style(str(cur)), entity_style.style(str(v))
    if entity_style.needs_person(a) or entity_style.needs_person(b):
        return False
    return a.styled.strip().casefold() == b.styled.strip().casefold()


def same_value(cur, v):
    """Equal as text, as numbers, or as a percent ('70.00%' vs the sheet's 0.7) -- and a staged
    figure equal to the live one rounded to the staged figure's decimals is the same value: the
    snapshot CSV carries the sheet's 2-decimal display, so a line copied from it ('56.33', '32.57%')
    would otherwise write the rounding back over the precise live cell (56.327, 0.32565) and, on a
    ref line, swap the cell's refs for its own (P2578, P3170, P0392, 2026-10-14)."""
    a, b = str(cur).strip(), str(v).strip()
    if a == b:
        return True

    def num(x):
        x = x.replace(",", "")   # the snapshot's display text carries thousands separators ('246,000.00')
        try:
            return float(x[:-1]) / 100 if x.endswith("%") else float(x)
        except ValueError:
            return None
    na, nb = num(a), num(b)
    if na is None or nb is None:
        return False
    if abs(na - nb) < 1e-9:
        return True
    m = re.fullmatch(r"-?[\d,]*\.(\d+)(%?)", b)
    if not m or len(m.group(1)) > 6:
        return False
    try:
        live = Decimal(a.rstrip("%").replace(",", "")) / (100 if a.endswith("%") else 1) * (100 if m.group(2) else 1)
        shown = live.quantize(Decimal(1).scaleb(-len(m.group(1))), rounding=ROUND_HALF_UP)
        return shown == Decimal(b.rstrip("%").replace(",", ""))
    except InvalidOperation:
        return False


def coerce(v, col=""):
    s = str(v).strip()
    if GROUPED.match(s) and re.search(r"Capacity|Cost|Length", str(col)):    # never Diameter, where '500,530' is two values; under RAW '350,000.00' would land as text the km/bcm formulas cannot read (2026-12-20, P2557)
        s = s.replace(",", "")
    if "Month" in str(col) and month_number(s) is not None:
        return month_number(s)
    if PCT.match(s):        # '75.00%' -> 0.75; under RAW the string would land as text the % columns can't sum
        return round(float(s[:-1]) / 100, 10)
    if NUM.match(s):
        f = float(s)
        if str(col).endswith("%") and f > 1:    # a percent column holds a fraction: a staged '100.00' is 1, not 10,000%
            f = round(f / 100, 10)
        return int(f) if f == int(f) and "." not in s else f
    return s


def person_call(l):
    """True when a person's live call speaks for the line: store.reviewed() of the record
    store.overlay laid on it (its `reviewed`, `decided_by`, `decision`). A push or backend-sync
    record never counts; a push record after the accept marks it `applied`, it does not undecide it."""
    return bool(l.get("reviewed")) and store.reviewed({"reviewer": l.get("decided_by"),
                                                      "undecided": l.get("decision") is None})


def accepted_lines(ds):
    """(pid, line) for every line a PERSON accepted (person_call)."""
    out = []
    for p in ds["pipelines"]:
        for l in p["lines"]:
            if person_call(l) and l.get("decision") == "accept" and l["kind"] in PUSH_KINDS:
                out.append((l.get("pid") or (p["pid"] if "pid" in p else p.get("project_id")), l))
    return out


GEO_PARTS = ("Location", "Prefecture/District", "State/Province", "CountryOrArea")
COARSE = ("Prefecture/District", "State/Province", "CountryOrArea")


def parse_suggest(text, tab):
    """`Col=value; Col2=value2` -> {col: value} when every Col is a column of the tab, else None. A `;`
    splits only where a `Col=` follows, so a value may hold one (`Operator=A LLC; B LLC`)."""
    out = {}
    cols = "|".join(re.escape(c) for c in sorted(tab.col, key=len, reverse=True))
    for part in re.split(r";\s*(?=(?:" + cols + r")\s*=)", str(text or "")):
        c, eq, v = part.partition("=")
        if not eq or c.strip() not in tab.col or re.search(r";\s*[A-Za-z][\w%/ \[\]]*=", v):
            return None         # a `; Typo=` in the value names a column the tab does not have
        out[c.strip()] = v.strip()
    return out or None


def suggest_writes(l, text, tab):
    """({col: value} the suggestion writes, why-not). A ref line takes URLs onto its `[ref]` cell
    (returned as {}: the ref cell is handled by the caller from `proposed_refs`)."""
    named = parse_suggest(text, tab)
    if named:
        return named, ""
    text = str(text or "").strip()
    if not text:
        return None, "suggestion has no value (note only)"
    if l["kind"] == "status":
        return {"Status": text}, ""
    if l["kind"] in ("fill", "oo"):
        cols = [c for c, v in (l.get("proposed_values") or {}).items() if v not in (None, "")]
        if len(cols) == 1:
            return {cols[0]: text}, ""
    if l["kind"] == "ref" and not all(re.match(r"https?://", u) for u in split_urls(text)):
        # a ref line whose one value column is a real cell (P0147 FuelSource): a bare value goes there
        cols = [c for c in (l.get("value_cols") or []) if c in tab.col and not c.endswith("[ref]")]
        if len(cols) == 1:
            return {cols[0]: text}, ""
    if l["kind"] == "ref" and all(re.match(r"https?://", u) for u in split_urls(text)):
        return {}, ""
    cols = ", ".join((l.get("value_cols") or [])[:4]) or "a column"
    return None, f"suggested value {text[:30]!r} names no cell; resave as 'Column=value' (e.g. {cols.split(', ')[0]}=...)"


def geo_concerns(pid, row, writes, tab):
    """Concerns a suggest's geography writes raise: a coarser cell (state / prefecture / country)
    written next to a non-blank location cell of the same Start/End group that stays as it was."""
    out = []
    for end in ("Start", "End"):
        hit = [c for c in writes if c.startswith(end) and c[len(end):] in COARSE]
        if not hit:
            continue
        stale = [f"{end}{p}" for p in GEO_PARTS if f"{end}{p}" in tab.col and f"{end}{p}" not in writes
                 and p not in ("CountryOrArea",) and str(tab.cell(row, f"{end}{p}")).strip()]
        if stale:
            out.append({"pid": pid, "sheet_row": row, "written": {c: writes[c] for c in hit}, "check": stale,
                        "text": f"{', '.join(hit)} set to {', '.join(repr(str(writes[c])) for c in hit)}, but "
                                + "; ".join(f"{c} still reads {str(tab.cell(row, c))!r}" for c in stale)
                                + " -- check it still fits"})
    return out


def pushable_lines(ds):
    """(pid, line, decision) for every line a PERSON accepted or suggested a value for. A rival suggest
    (a concern's candidate taken instead of the proposal) is included: build_plan writes the
    concern's candidate cells (Baird 2026-10-02)."""
    out = []
    for p in ds["pipelines"]:
        for l in p["lines"]:
            if person_call(l) and l["kind"] in PUSH_KINDS:
                if l.get("decision") == "accept" or l.get("decision") == "suggest":
                    # a name card's lines each carry their own ProjectID (review_data._line)
                    out.append((l.get("pid") or (p["pid"] if "pid" in p else p.get("project_id")), l, l["decision"]))
    return out


def pushed(l):
    """The push record's timestamp when push.py already wrote this line, else ''."""
    a = l.get("applied") or {}
    return (a.get("at") or "?") if a.get("by") == "push" else ""


def newer(a, b):
    """Record `a` was written after record `b` (ISO timestamps with offsets; text order as a fallback)."""
    ta, tb = (a or {}).get("ts") or "", (b or {}).get("ts") or ""
    try:
        return datetime.fromisoformat(ta) > datetime.fromisoformat(tb)
    except (TypeError, ValueError):
        return ta > tb


BACKUP_NAME = re.compile(r"sheet-write-(\d{4}-\d{2}-\d{2})(?:-(\d{4}))?-review-app-push(?:-\d+)?\.csv$")
_LATEST = None


def latest_pushes():
    """{(tab title, ProjectID, column): (when, after)} -- the newest value push.py itself wrote to each
    cell, read from its backup CSVs in notes/ (minute precision; a date-only name counts as midnight)."""
    global _LATEST
    if _LATEST is None:
        _LATEST = {}
        for f in sorted((ROOT / "notes").glob("sheet-write-*-review-app-push*.csv")):
            m = BACKUP_NAME.search(f.name)
            if not m:
                continue
            when = datetime.strptime(m.group(1) + (m.group(2) or "0000"), "%Y-%m-%d%H%M").replace(tzinfo=ET)
            with f.open(newline="", encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    k = (r.get("tab") or "", r.get("ProjectID") or "", r.get("column") or "")
                    if all(k) and (k not in _LATEST or _LATEST[k][0] <= when):
                        _LATEST[k] = (when, r.get("after") or "")
    return _LATEST


def superseded(l, rec, tab, row, pid, writes):
    """Why this line is superseded by a later push, or "": a cell it would write holds the value a
    push.py run newer than the person's call on the line wrote."""
    try:
        decided = datetime.fromisoformat(str((rec or {}).get("ts") or ""))
    except ValueError:
        return ""
    if decided.tzinfo is None:
        decided = decided.replace(tzinfo=ET)
    out = []
    for c in writes:
        hit = latest_pushes().get((tab.title, pid, c))
        if hit and hit[0] > decided and same_value(tab.cell(row, c), hit[1]):
            out.append(f"{c} {str(hit[1])[:40]!r} was pushed {hit[0]:%Y-%m-%d %H:%M}")
    return ("superseded: decided " + f"{decided:%Y-%m-%d %H:%M}, but " + "; ".join(out)) if out else ""


def staleness(l, rec, tab, row):
    """Why this accepted line is stale, or "" -- the backend cells it was judged against
    (review_data.BASIS_FIELDS) as they are on the LIVE tab vs as the reviewer saw them. Two tests:
    the record's `basis` against the line's (the snapshot moved under the decision; a record with
    no basis -- pre-ledger -- is not judged on it), then every basis cell on the live tab against the
    snapshot's (the sheet moved since the pull)."""
    why = []
    if rec and rec.get("basis") and l.get("basis") and rec["basis"] != l["basis"]:
        why.append(f"decided against snapshot {rec.get('snapshot') or '?'}, cells differ now")
    cells = dict(l.get("current") or {})
    if l.get("ref_col"):
        cells[l["ref_col"]] = l.get("current_ref") or ""
    if "current_status" in l:
        cells["Status"] = l.get("current_status") or ""
    for c, was in cells.items():
        if c not in tab.col:
            continue
        live = tab.cell(row, c)
        if not same_value(live, was):
            why.append(f"{c} was {str(was)[:40]!r}, live {str(live)[:40]!r}")
    return "; ".join(why)


def operator_list_in_style(value):
    """Is `value` two or more operators joined by `; `, each one already in the ownership team's style?
    (Baird 2026-10-22: two operators in one cell is fine when each is styled.)"""
    if "; " not in value or "/" in value:
        return False
    parts = value.split("; ")
    if any(not p.strip() or p != p.strip() for p in parts):
        return False
    for p in parts:
        st = entity_style.style(p)
        if st.changed or entity_style.needs_person(st):
            return False
    return True


def unstyled_names(writes):
    """[(col, value, styled, why)] for the Owner<N> / Operator cells a line would write in a spelling the
    ownership team would not use: `why` is "restyle" where adopting the team's spelling needs no person,
    else the styler's flags for a cell it holds for a person (see module doc)."""
    out = []
    for c, v in writes.items():
        sv = str(v or "").strip()
        if not NAME_COL.fullmatch(str(c)) or not sv:
            continue
        ruled = sv in {v.get("styled") for v in entity_style.rulings()["names"].values()}   # a named ruling is not a note (2026-10-22, P5624)
        db = entity_style._lookup_exact(sv)     # nor is an entity database name, however long (2026-11-24, P4659)
        ruled = ruled or bool(db and db.get("entity_id") and db["name"] == sv)
        if not ruled and (len(sv.split()) > 12 or re.search(r"\s[\u2013\u2014-]\s+[a-z]", sv)):
            # a sentence, not a name: P1783's concern candidate carried its note into Owner1 (2026-10-20)
            out.append((c, sv, "", "held: note text, not a company name"))
            continue
        st = entity_style.style(sv)
        if c == "Operator" and operator_list_in_style(sv):
            continue
        if entity_style.owner_list(c, sv):      # one company per Owner<N>; a ruling on a list is the Operator cell's
            out.append((c, sv, st.styled, "held: multi_owner"))
        elif entity_style.needs_person(st):
            out.append((c, sv, st.styled, "held: " + ", ".join(st.flags)))
        elif st.changed and entity_style.adoptable(st):
            out.append((c, sv, st.styled, "restyle"))
    return out


def build_plan(commodity="gas", include_stale=False, allow_unstyled=False, country=None, hold_keys=()):
    root = staged_store.BATCHES_ROOT
    countries = scopes.included(commodity, None)
    if country:                         # one country's accepts only (it must be in the review-app batch)
        if country not in countries:
            sys.exit(f"ABORT: {country!r} is not in the review-app batch for {commodity}: {countries}")
        countries = [country]
    dirs, dc = review_data._country_dirs(countries, commodity, root, None)
    ds, _ = review_data.build(dirs, countries, commodity, root=root, dir_country=dc)
    ds["scope"]["batch"] = True
    paths = store.dir_paths(ds, root.parent)
    store.overlay(ds, paths)
    logs = {d: store.calls(store.read_log(p)) for d, p in paths.items()}
    tabs = {"tracker": Tab(*TABS[("tracker", commodity)]), "oo": Tab(OO_TITLE, OO_HEADER)}
    cells, skipped, meta, stale = {}, [], {}, []     # (tab, row, col) -> {"after", "before", "pid", "lines": [keys]}
    meta["__scope__"] = dict(zip(("id", "snapshot"), ledger.scope_of(ds)))
    concerns = []
    linked = []                         # (line key, col, value) -- a link bound for a name column
    unstyled = []                       # (line key, col, value, styled) -- the owner-style guard
    row_lines = {}                      # (tab, row, pid) -> [style_only flags of the lines on it]
    lines = list(pushable_lines(ds))
    # every proposed ref is re-opened here, whatever the shard's own `verifications` said: a dead
    # link (404/410 through the full fetch ladder) never reaches the sheet (P0753, 2026-10-17)
    live = ref_recheck.liveness([u for _, l, _ in lines if not pushed(l)          # a re-planned pushed line
                                 for u in (l.get("proposed_refs") or [])], quiet=False)   # is checked below
    for pid, l, dec in lines:
        pid = pid or parse_key(l["key"])[1]
        tab = tabs["oo" if l["kind"] == "oo" else "tracker"]
        tname = "oo" if l["kind"] == "oo" else "tracker"
        if l["key"] in hold_keys:   # --hold: a line left out of this plan (its decision stands; re-plan to push it)
            skipped.append((l["key"], "held back by --hold"))
            continue
        row = tab.locate(pid, l["sheet_row"])
        if row is None:
            skipped.append((l["key"], "row not found / ambiguous on the live tab"))
            continue
        prec, mrec = store.speaker(logs.get(l["dir"], {}), l["key"])
        if pushed(l) and not (prec and mrec and newer(prec, mrec)):
            skipped.append((l["key"], f"already pushed {pushed(l)}"))      # a newer person call re-plans it
            continue
        writes, bad = {}, None
        values = l.get("proposed_values") or {}
        own_urls = None                 # refs the reviewer named in their own suggestion
        rv = store.rival_of(l, l["rival"]) if dec == "suggest" and l.get("rival") else None
        if rv:                          # a concern's candidate taken: its cells, backed by the concern's refs
            values = dict(rv["cols"])
        elif dec == "suggest":
            values, why_not = suggest_writes(l, l.get("suggested_value"), tab)
            if values is None:
                skipped.append((l["key"], why_not))
                continue
            if l.get("ref_col") in values:      # `Capacity=5.8; Capacity [ref]=URL`: their ref backs their value
                own_urls = split_urls(values.pop(l["ref_col"]))
        for c, v in values.items():
            if v in (None, ""):
                # a blank proposal over a filled cell is a CLEAR (the page draws it "(clear)" and the
                # reviewer accepted it as such); never on a ref-only line, where blanks are placeholders
                if v is None or l["kind"] == "ref" or c not in tab.col or str(tab.cell(row, c)).strip() == "":
                    continue
                writes[c] = ""
                continue
            if c not in tab.col:
                bad = f"column {c} missing on the live tab"
                break
            cur = tab.cell(row, c)
            if str(cur).strip() == "":
                writes[c] = coerce(v, c)
            elif same_value(cur, v) or same_value(cur, coerce(v, c)):     # 'February' is the live 2
                continue
            elif l["kind"] == "ref" and dec == "accept":    # an accepted ref backs a value, never changes one (2026-10-16)
                bad = f"ref backs {c} {str(v)[:40]!r}, sheet now says {str(cur)[:40]!r}"
                break
            else:                       # an accepted change overwrites: the click is the authorization
                writes[c] = coerce(v, c) if not (l["kind"] in ("status", "fill") and c == "Status") else str(v)
        if bad:
            skipped.append((l["key"], bad))
            continue
        rc = l.get("ref_col") or ""
        if rc:
            if rc not in tab.col:
                skipped.append((l["key"], f"column {rc} missing on the live tab"))
                continue
            cleared, changed = [], []
            for c, v in writes.items():
                if tname == "tracker" and tab.ref_of(c) not in (None, rc):   # another cluster's value: its own [ref] below
                    continue
                if c in ALIAS_COLS:     # a name's pages ride in Status [ref] beside the status refs: append only
                    continue
                if c != rc and str(tab.cell(row, c)).strip() != "":
                    if v != "" and respelling(c, tab.cell(row, c), v):     # same company: refs still back it
                        continue
                    (cleared if v == "" else changed).append(c)
            remaining = [c for c in (l.get("value_cols") or []) if c in tab.col and c not in cleared
                         and str(writes.get(c, tab.cell(row, c))).strip() != ""]
            urls = (rv["refs"] if rv else l.get("proposed_refs")) or []
            if own_urls:
                urls = own_urls
            if dec == "suggest" and not values:       # a URL suggestion: those URLs, additively
                urls = split_urls(l["suggested_value"])
            dead = [u for u in urls if (live.get(u) or ref_recheck.liveness([u]).get(u) or {}).get("dead")]
            if dead:
                skipped.append((l["key"], f"dead ref ({live.get(dead[0], {}).get('status', '404')}): {dead[0]}"
                                          " -- python scripts/ref_recheck.py --fix-wayback, or find another source"))
                continue
            w = ref_write(tab.cell(row, rc), urls, cleared, changed, remaining)
            if isinstance(w, tuple):
                skipped.append((l["key"], w[1]))
                continue
            if w is not None:
                writes[rc] = w
            # a value the line writes outside its own [ref] cluster gets that cluster's [ref] the same
            # way: a status change's StartYear1 is backed in Start [ref], not only Status [ref]
            # (P0241, 2026-10-16: the new start year went to the sheet uncited)
            why_not = None
            for orc in (sorted({tab.ref_of(c) for c in writes} - {None, rc}) if tname == "tracker" else []):
                if orc not in tab.col or orc in writes:
                    continue
                ovc = [c for c in tab.clusters()[orc] if c in tab.col]
                o_live = {c: str(tab.cell(row, c)).strip() for c in ovc}
                o_cleared = [c for c in ovc if c in writes and writes[c] == "" and o_live[c]]
                o_changed = [c for c in ovc if c in writes and writes[c] != "" and o_live[c]]
                o_remaining = [c for c in ovc if c not in o_cleared and str(writes.get(c, o_live[c])).strip() != ""]
                ow = ref_write(tab.cell(row, orc), urls, o_cleared, o_changed, o_remaining)
                if isinstance(ow, tuple):
                    why_not = f"{orc}: {ow[1]}"
                    break
                if ow is not None:
                    writes[orc] = ow
            if why_not:
                skipped.append((l["key"], why_not))
                continue
        if not writes:
            skipped.append((l["key"], "already in the backend"))
            continue
        why = staleness(l, prec, tab, row)
        sup = superseded(l, prec, tab, row, pid, writes) if why else ""
        if sup:                         # never overridden by --include-stale
            skipped.append((l["key"], sup))
            continue
        if why:
            stale.append((l["key"], why))
            if not include_stale:
                skipped.append((l["key"], "stale: " + why))
                continue
        # judged only on lines that stay in the plan: a superseded or stale line writes nothing (P7861's
        # 10-02 owner line, 2026-10-18, refused a plan it was never going to be part of)
        links = links_in_names(writes.items())
        linked += [(l["key"],) + x for x in links]
        unstyled += [(l["key"],) + u for u in unstyled_names({c: v for c, v in writes.items()
                                                              if c not in {x[0] for x in links}})]
        meta[l["key"]] = {"kind": l["kind"], "sheet_row": row, "ref_col": rc or l.get("column") or "", "decision": dec}
        if dec == "suggest":
            concerns += [dict(c, key=l["key"]) for c in geo_concerns(pid, row, writes, tab)]
        for c, v in writes.items():
            k = (tname, row, c)
            if k in cells and cells[k]["after"] != v:
                if c.endswith("[ref]"):        # two lines on one ref cell: union
                    text, _ = add_refs(str(cells[k]["after"]), split_urls(v))
                    cells[k]["after"] = text
                else:
                    sys.exit(f"ABORT: two accepted lines want different values for {k}: {cells[k]['after']!r} vs {v!r}")
            elif k not in cells:
                cells[k] = {"before": tab.cell(row, c), "after": v, "pid": pid, "lines": []}
            cells[k]["lines"].append(l["key"])
            row_lines.setdefault((tname, row, pid), []).append(bool(l.get("style_only")))
    if linked:
        print(f"LINK IN A NAME COLUMN: {len(linked)} cell(s) (a staged record's `ref_col` must be a [ref] "
              "column or blank; fix the record, or --hold the line, then re-plan):", file=sys.stderr)
        for key, c, v in linked:
            print(f"  {key} {c}: {v!r}", file=sys.stderr)
        sys.exit("REFUSED: the plan would write a link into a name column")
    if unstyled:
        print(f"OWNER STYLE: {len(unstyled)} cell(s) would be written in a spelling the ownership team "
              "would not use (restyle: scripts/restyle_staged_owners.py; held: suggest the right value "
              "or rule on the name in data/owner_rulings.json; then re-plan):", file=sys.stderr)
        for key, c, v, st, why in unstyled:
            print(f"  {key} {c}: {v!r} -> {st!r} [{why}]", file=sys.stderr)
        if not allow_unstyled:
            sys.exit("REFUSED: unstyled owner/operator names in the plan (--allow-unstyled overrides)")
    style_only_rows = {k for k, flags in row_lines.items() if flags and all(flags)}
    stamp_cells({(t, r, d["pid"]) for (t, r, _), d in cells.items()}, tabs, cells, style_only_rows)
    plan = []
    for (tname, row, c), d in sorted(cells.items(), key=lambda x: (x[0][0], x[0][1], tabs[x[0][0]].col[x[0][2]])):
        tab = tabs[tname]
        if str(d["before"]).startswith("="):
            sys.exit(f"ABORT: formula cell {tab.title}!{a1(tab.col[c])}{row}")
        plan.append({"tab": tab.title, "tabkey": tname, "column": c, "cell": f"{a1(tab.col[c])}{row}", "sheet_row": row,
                     "ProjectID": d["pid"], "before": d["before"], "after": d["after"], "lines": sorted(set(d["lines"])),
                     "replaces": bool(str(d["before"]).strip()) and not c.endswith("[ref]")})
    meta["__stale__"] = stale
    meta["__concerns__"] = concerns
    meta["__unstyled__"] = unstyled
    meta["__style_only_rows__"] = sorted(f"{t}:{r}:{p}" for t, r, p in style_only_rows)
    return plan, skipped, meta


def token(plan):
    return hashlib.sha1(json.dumps(plan, sort_keys=True).encode()).hexdigest()[:12]


def save_plan(plan, meta, commodity="gas"):
    """Write work/push_plan.json (what --apply and the review server's push button read)."""
    out = ROOT / "work" / "push_plan.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"token": token(plan), "commodity": commodity, "plan": plan, "meta": meta,
                               "stale": meta.get("__stale__", []), "concerns": meta.get("__concerns__", [])}, ensure_ascii=False, indent=1))
    return out


def show(plan, skipped, concerns=()):
    for p in plan:
        a = str(p["after"])
        b = str(p["before"])
        tag = "REPLACES " if p.get("replaces") else ""
        print(f"{p['tab']}!{p['cell']:8} {p['ProjectID']} {p['column']:18} {tag}{b[:50]!r} -> {a[:110]!r}")
    n_rep = sum(1 for p in plan if p.get("replaces"))
    print(f"\n{len(plan)} cells in the plan ({n_rep} replace a value the reviewer saw); token {token(plan)}")
    for k, why in skipped:
        print(f"  skipped {k.split('::')[1]}: {why}")
    for c in concerns:
        print(f"  CONCERN {c['pid']} row {c['sheet_row']}: {c['text']}")
    n = sum(1 for _, why in skipped if why.startswith("stale:"))
    if n:
        print(f"  {n} stale line(s) skipped: the backend changed under the decision (--include-stale pushes them anyway)")


def _read_cells(title, ps, render, chunk=100):
    """Cell-scoped batchGet in chunks: the ranges ride in the query string, so ~1,400 of them
    in one call return HTTP 400 (2026-10-02, the 1,470-cell US gas push)."""
    out = []
    for i in range(0, len(ps), chunk):
        part = ps[i:i + chunk]
        got = gws("gws-gem", "batchGet", "--params", json.dumps({
            "spreadsheetId": SHEET_ID, "ranges": [f"'{title}'!{p['cell']}" for p in part],
            "valueRenderOption": render, "majorDimension": "ROWS"}))["valueRanges"]
        assert len(got) == len(part), f"got {len(got)} ranges, asked {len(part)}"
        out += got
    return out


def apply(plan_path):
    pl = json.loads(Path(plan_path).read_text())
    plan = pl["plan"]
    assert token(plan) == pl["token"], "plan file was edited"
    linked = links_in_names((p["column"], p["after"]) for p in plan)
    if linked:
        sys.exit(f"REFUSED: the plan would write a link into a name column: {linked}")
    # 1. pre-read with FORMULA: nothing may have changed since the plan, no formulas
    by_tab = {}
    for p in plan:
        by_tab.setdefault(p["tab"], []).append(p)
    for title, ps in by_tab.items():
        got = _read_cells(title, ps, "FORMULA")
        for p, vr in zip(ps, got):
            cur = ((vr.get("values") or [[""]])[0] or [""])[0]
            if str(cur).startswith("="):
                sys.exit(f"ABORT formula at {title}!{p['cell']}")
            if str(cur) != str(p["before"]):
                sys.exit(f"ABORT {title}!{p['cell']} changed since the plan: {cur!r} != {p['before']!r}")
    # 2. backup
    # one file per push, never overwritten: the date-only name clobbered the morning's committed
    # backup on the second push of 2026-10-01 (restored from git; that run's file is `-3`).
    stamp = datetime.now(ET).strftime("%Y-%m-%d-%H%M")
    bk = ROOT / "notes" / f"sheet-write-{stamp}-review-app-push.csv"
    n = 2
    while bk.exists():
        bk = bk.with_name(f"sheet-write-{stamp}-review-app-push-{n}.csv")
        n += 1
    with bk.open("x", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tab", "column", "cell", "sheet_row", "ProjectID", "before", "after"])
        for p in plan:
            w.writerow([p["tab"], p["column"], p["cell"], p["sheet_row"], p["ProjectID"], p["before"], p["after"]])
    print("backup:", bk)
    # 3. write, RAW, cell-scoped
    data = [{"range": f"'{p['tab']}'!{p['cell']}", "majorDimension": "ROWS", "values": [[p["after"]]]} for p in plan]
    for i in range(0, len(data), 100):
        resp = gws("gws-gem-write", "batchUpdate", "--params", json.dumps({"spreadsheetId": SHEET_ID}),
                   "--json", json.dumps({"valueInputOption": "RAW", "data": data[i:i + 100]}))
        print("batchUpdate:", resp.get("totalUpdatedCells"), "cells")
    # 4. verify
    bad = 0
    for title, ps in by_tab.items():
        got = _read_cells(title, ps, "UNFORMATTED_VALUE")
        for p, vr in zip(ps, got):
            cur = ((vr.get("values") or [[""]])[0] or [""])[0]
            if str(cur) != str(p["after"]) and not (isinstance(p["after"], (int, float)) and float(cur) == float(p["after"])):
                bad += 1
                print(f"MISMATCH {title}!{p['cell']}: got {cur!r} want {p['after']!r}", file=sys.stderr)
    if bad:
        sys.exit(f"{bad} cells failed verification")
    print(f"verified: all {len(plan)} cells read back as planned")
    record_push(pl, plan)


def record_push(pl, plan):
    # 5. `push` machine records (a machine record is not a click; the line shows as applied): to the
    #    decision store first (ledger, origin 'push'), then each staging dir's log; + push_log
    if not pl.get("meta"):          # a stamp-only plan has no review lines to mark applied
        return
    ts = datetime.now(ET).isoformat(timespec="seconds")
    meta, recs, dirs = pl["meta"], [], {}
    sc = meta.get("__scope__") or {}
    for k, m in sorted(meta.items()):
        if k.startswith("__"):
            continue
        d, pid = parse_key(k)[:2]
        dirs[d] = ROOT / d
        recs.append({"key": k, "dir": d, "pid": pid, "sheet_row": m["sheet_row"],
                     "ref_col": m["ref_col"], "kind": m["kind"], "decision": "accept", "suggested_value": "",
                     "note": f"written to the sheet by review_app/push.py {ts}", "reviewer": "push", "ts": ts,
                     "undecided": False})
    cfg = pull.config()
    if cfg.get("store_sheet_id"):
        led = ledger.Ledger(cfg["store_sheet_id"], sc.get("id") or f"review-app-{pl.get('commodity', 'gas')}",
                            sc.get("snapshot") or "", "push")
        for k in range(0, len(recs), 100):       # one gws call per 100: ~1,100 records overflow the argument limit
            store.append_records(recs[k:k + 100], dirs, sink=led.sink)
        print(f"push records in the decision store: rows {recs[0].get('row')}-{recs[-1].get('row')}")
    else:
        print("WARNING: no decision store configured; push records written to the staging dirs only", file=sys.stderr)
        store.append_records(recs, dirs)
    for d in dirs:
        with (ROOT / d / "push_log.jsonl").open("a", encoding="utf-8") as f:
            for p in plan:
                if any(k.startswith(d + "::") for k in p["lines"]):
                    f.write(json.dumps({"keys": p["lines"], "range": f"{p['tab']}!{p['cell']}", "before": p["before"],
                                        "after": p["after"], "ts": ts}, ensure_ascii=False) + "\n")
    print(f"push records written for {len(recs)} lines in {len(dirs)} staging dirs")
    print("NEXT, before reporting the push: rebuild + republish the review page so it matches the sheet "
          "(build_all.py, Artifact publish, build_all.py --mark-published <page>)")
    if pl.get("concerns"):
        cf = ROOT / "notes" / "push_concerns.csv"
        new = not cf.exists()
        with cf.open("a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["ts", "ProjectID", "sheet_row", "cells_to_check", "concern", "line_key"])
            for c in pl["concerns"]:
                w.writerow([ts, c["pid"], c["sheet_row"], "; ".join(c["check"]), c["text"], c["key"]])
        print(f"{len(pl['concerns'])} concern(s) appended to {cf.relative_to(ROOT)}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--commodity", default="gas")
    ap.add_argument("--country", help="plan only this country's accepts (default: every country in the review-app batch)")
    ap.add_argument("--include-stale", action="store_true",
                    help="plan lines whose backend cells changed since they were decided (default: skip, listed)")
    ap.add_argument("--apply", metavar="PLAN", help="write this plan file (ASK BAIRD FIRST)")
    ap.add_argument("--hold", action="append", default=[], metavar="LINE_KEY",
                    help="leave this line out of the plan (repeatable); e.g. the one line an owner-style hold refuses, so the rest can go")
    ap.add_argument("--allow-unstyled", action="store_true",
                    help="plan even when an Owner<N>/Operator value is not in the ownership team's style (default: refuse)")
    ap.add_argument("--stamp-from", metavar="BACKUP_CSV",
                    help="plan ONLY the Researcher + LastUpdated stamps for the rows an earlier push's backup CSV wrote")
    ap.add_argument("--record-only", metavar="PLAN",
                    help="step 5 alone: write the `push` records for a plan whose cells were already written and verified")
    a = ap.parse_args(argv)
    if a.stamp_from:
        rows = set()
        tabs = {"tracker": Tab(*TABS[("tracker", a.commodity)]), "oo": Tab(OO_TITLE, OO_HEADER)}
        by_title = {t.title: k for k, t in tabs.items()}
        for r in csv.DictReader(open(a.stamp_from, encoding="utf-8")):
            k = by_title[r["tab"]]
            row = tabs[k].locate(r["ProjectID"], r["sheet_row"])
            if row is None:
                sys.exit(f"ABORT: {r['ProjectID']} row {r['sheet_row']} not found on {r['tab']}")
            rows.add((k, row, r["ProjectID"]))
        cells = {}
        stamp_cells(rows, tabs, cells)
        plan = []
        for (tname, row, c), d in sorted(cells.items(), key=lambda x: (x[0][0], x[0][1], tabs[x[0][0]].col[x[0][2]])):
            tab = tabs[tname]
            if str(d["before"]).startswith("="):
                sys.exit(f"ABORT: formula cell {tab.title}!{a1(tab.col[c])}{row}")
            plan.append({"tab": tab.title, "tabkey": tname, "column": c, "cell": f"{a1(tab.col[c])}{row}", "sheet_row": row,
                         "ProjectID": d["pid"], "before": d["before"], "after": d["after"], "lines": [], "replaces": False})
        show(plan, [], [])
        print("plan written:", save_plan(plan, {}, a.commodity))
        return
    if a.record_only:
        pl = json.loads(Path(a.record_only).read_text())
        return record_push(pl, pl["plan"])
    if a.apply:
        return apply(a.apply)
    plan, skipped, meta = build_plan(a.commodity, a.include_stale, a.allow_unstyled, a.country, hold_keys=set(a.hold))
    show(plan, skipped, meta.get("__concerns__", []))
    print("plan written:", save_plan(plan, meta, a.commodity))


if __name__ == "__main__":
    main()
