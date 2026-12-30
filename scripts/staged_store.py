#!/usr/bin/env python3
"""Canonical reader of the staged stores under batches/<scope>/staging/ — the
single join that keeps every downstream consumer (handoff assembly, wiki/route
QC, summaries) consistent with corrections that are already staged but not yet
applied to the live Sheet.

Layout: one scope dir per country+commodity (`batches/<country-slug>-<commodity>/`,
e.g. `batches/egypt-gas/`) holding `staging/<mode[-qualifier]>/` run dirs plus
`deliverables/` and `archive/`. A staging dir is visible to discovery only via a
store file (staged_resolutions.json / staged_new.json / staged_updates.json)
whose meta carries the scope; recon input runs (`staging/recon-*`) have no store
and are intentionally invisible here.

Two entry points:

  discover_staging_dirs(country, commodity)
      Scan of batches/*/staging/*: a dir is in scope when a store file's meta
      matches the requested country+commodity (fallback: the parent scope-dir
      name, with a WARN on stderr). Assembled packets (meta.mode qc/handoff) are skipped
      unless include_assembled=True — a packet's own records must not be
      re-imported as "prior staged work" into the next packet.

  load_staged_context(staging_dirs) -> ctx with:
      pending_values   {(project_id, column) -> {value, source_dir, tier,
                       class_out, kind}} from FILL records (class_out=
                       REFS_ADDED) and STATUS records (verdict change/stale).
      concerns         {project_id -> [{concern_type, verdict, ...,
                       source_dir}]} from __VALIDITY__ records with
                       concern_type != 'none' (full text; truncate at display).
      status_changes   {project_id -> [record]} — ALL __STATUS__ verdicts,
                       including confirm.
      ref_work         [record] — every HAS_REF / MISSING_REF unit, plus
                       ref_counts (Counter by class_out).
      route_staged     {project_id -> {class_out, source_dir, record}}.
      new_rows         [candidate + source_dir] from staged_new.json (all
                       classes); new_by_matched_pid indexes matched_existing
                       candidates by the GEM row they matched.
      updates          per-column change records from staged_updates.json
                       (targeted §5 Update batches); their `new` values also
                       land in pending_values (kind='update').
      researched_pids / audited_pids — as before (any __VALIDITY__ record
                       counts as existence-audited; the deep-sweep contract
                       puts existence first).

Keying is (project_id, column) — NEVER sheet_row, which drifts between
snapshots. Discovery candidates have no ProjectID; their stable identity is
(source_dir, slug) and they join sheet rows only via matched_project_id.

Used by wiki_alignment.py (emit WIKI_STALE_VS_STAGED instead of WIKI_UPDATE
when the sheet cell itself has a staged pending correction),
route_integrity.py, build_qc_staging.py (annotate flags "known — staged",
assemble staged_actions.json), and staged_summary.py.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

import normalize as N
from clean_notes import clean_store
from ref_pairs import OO_PRIMARY

REPO_ROOT = Path(__file__).resolve().parent.parent
BATCHES_ROOT = REPO_ROOT / "batches"

# files that make a staging dir visible to discovery (any one, meta-scoped)
_STORE_FILES = ("staged_resolutions.json", "staged_new.json",
                "staged_updates.json", "duplicates.json")

# the tracker-wide scope: update stores with NO country (owner-style normalization over the whole
# operators/owners tab, scripts/stage_owner_style.py). Invisible to _dir_scope / discover_staging_dirs
# (no country), found by trackerwide_dirs(); the review app lists it under this country name.
TRACKER_WIDE = "*"

# meta.mode values that mark a dir as an ASSEMBLED packet, not primary research
_ASSEMBLED_MODES = {"qc", "handoff"}

# mechanical-check / QC-flag field -> the validity concern_type that covers it
_FIELD_TO_CONCERN = {
    "Capacity": "spec", "CapacityUnits": "spec", "LengthKnown": "spec",
    "LengthKnownKm": "spec", "Diameter": "spec", "DiameterInMm": "spec",
    "ProjectLevelCost": "spec", "SegmentCost": "spec", "StartYear1": "spec",
    "StartLocation": "spec", "EndLocation": "spec",
    "StartCountryOrArea": "spec", "EndCountryOrArea": "spec",
    "Owner": "attribution", "Parent": "attribution", "Operator": "attribution",
    "FuelSource": "attribution",
    "PipelineName": "duplicate", "SegmentName": "duplicate",
    "Status": "classification",
}

# STATUS verdicts that mean a status change is pending
_STATUS_PENDING = {"change", "stale"}

# ref_work keeps the fields the handoff needs; drop the bulky value_cols echo
_REF_WORK_FIELDS = (
    "project_id", "sheet_row", "pipeline_name", "segment_name", "ref_col",
    "class_in", "class_out", "current_ref", "primary_value_col",
    "primary_value", "values", "proposed_refs", "verifications", "tier",
    "independent", "source_language", "researcher_notes", "wiki", "tab",
)

# Owner [ref] / Operator [ref] exist only on the "Pipeline operators/owners"
# backend tab — FILL records from the deep sweep don't carry a tab field, so
# derive it from the ref col (keeps the workbook's Target-tab routing correct).
_OO_REF_COLS = frozenset(OO_PRIMARY)


def _with_tab(rec: dict) -> dict:
    if not rec.get("tab") and rec.get("ref_col") in _OO_REF_COLS:
        rec["tab"] = "operators_owners"
    return rec

_STATUS_FIELDS = (
    "project_id", "sheet_row", "pipeline_name", "segment_name", "verdict",
    "class_out", "current_status", "proposed_status", "values",
    "evidence_date", "staleness_rule", "proposed_refs", "verifications",
    "tier", "independent", "researcher_notes", "wiki",
)


_META_KEYS = ("scope", "country", "commodity", "tracker", "mode", "style_only")


def read_meta(f: Path) -> dict | None:
    """The meta fields that dir discovery reads from one store file, or None when the file cannot be read or parsed."""
    try:
        meta = json.loads(Path(f).read_text()).get("meta", {})
    except (json.JSONDecodeError, OSError):
        return None
    return {k: meta[k] for k in _META_KEYS if k in meta}


_meta = read_meta      # meta_cache() swaps this while a review page check runs


@contextmanager
def meta_cache(cache):
    """Inside the block, store meta is read through `cache` (a review_core.pages.FileCache), so a store file whose size and modification time did not change is not parsed again. The review page check uses it: discovery parses every store file under batches/ just to read its meta."""
    global _meta
    old = _meta
    _meta = lambda f: cache.file("staged-meta", f, read_meta)
    try:
        yield
    finally:
        _meta = old


def _dir_scope(d: Path) -> tuple[str, str] | None:
    """(normalized_country, commodity) for a staging dir, or None if no
    store file exists / carries scope metadata."""
    for fn in _STORE_FILES:
        f = d / fn
        if not f.exists():
            continue
        meta = _meta(f)
        if meta is None:
            continue
        scope = meta.get("scope") or {}
        country = scope.get("country", "") or meta.get("country", "")
        commodity = (meta.get("commodity") or scope.get("tracker")
                     or scope.get("commodity") or meta.get("tracker") or "")
        if country and commodity:
            return N.normalize_country(country), commodity.lower()
    return None


def trackerwide_dirs(root: str | Path = BATCHES_ROOT) -> list[Path]:
    """Staging dirs of the tracker-wide scope: a `staged_updates.json` whose meta says
    `style_only` and names no country."""
    out = []
    for d in sorted(Path(root).glob("*/staging/*")):
        f = d / "staged_updates.json"
        if not d.is_dir() or not f.exists():
            continue
        meta = _meta(f)
        if meta is None:
            continue
        if meta.get("style_only") and not (meta.get("country") or (meta.get("scope") or {}).get("country")):
            out.append(d)
    return out


def _dir_mode(d: Path) -> str:
    for fn in ("staged_resolutions.json", "staged_updates.json",
               "staged_new.json", "duplicates.json"):
        f = d / fn
        if not f.exists():
            continue
        meta = _meta(f)
        mode = meta.get("mode", "") if meta else ""
        if mode:
            return mode
    return ""


def scope_dirname(country: str, commodity: str) -> str:
    """Canonical scope-dir slug: `<country-slug>-<commodity>`
    (e.g. 'saudi-arabia-gas', 'united-states-oil')."""
    return (f"{N.normalize_country(country).lower().replace(' ', '-')}"
            f"-{commodity.lower()}")


def dir_label(d: Path) -> str:
    """Provenance label for records from this staging dir. Scope-qualified
    ('egypt-gas/annual') so run names like 'annual' or 'qc' stay unambiguous
    across scopes."""
    d = Path(d)
    if d.parent.name == "staging":
        return f"{d.parent.parent.name}/{d.name}"
    return d.name


_WARNED: set[str] = set()     # dirs already warned about in this process


def scope_dir_fallback(d: Path, country: str, commodity: str) -> bool:
    """The fallback match for a staging dir whose store files carry no scope: it has a store
    file and sits under the scope dir named for this country+commodity. One WARN per dir per
    process, on stderr. Shared by discover_staging_dirs and review_app/scopes.researched."""
    d = Path(d)
    if not any((d / fn).exists() for fn in _STORE_FILES):
        return False
    if d.parent.parent.name != scope_dirname(country, commodity):
        return False
    label = dir_label(d)
    if label not in _WARNED:
        _WARNED.add(label)
        print(f"WARN dir {label}: store meta lacks scope; matched on parent scope-dir name",
              file=sys.stderr)
    return True


def discover_staging_dirs(country: str, commodity: str,
                          root: str | Path = BATCHES_ROOT,
                          exclude: tuple | list = (),
                          include_assembled: bool = False) -> list[Path]:
    """All staging dirs (batches/*/staging/*) holding staged work for this
    country+commodity.

    Matching is on store metadata (meta.scope.country + meta.commodity /
    meta.scope.tracker, or update-store meta.country + meta.tracker); dirs
    whose stores lack scope fields fall back to the parent scope-dir name
    with a WARN on stderr (scope_dir_fallback). Assembled packets (meta.mode qc/handoff) are excluded unless
    include_assembled. `exclude` paths (e.g. the packet's own dir) are always
    skipped.
    """
    root = Path(root)
    want = (N.normalize_country(country), commodity.lower())
    skip = {Path(e).resolve() for e in exclude}
    out = []
    if not root.is_dir():
        return out
    for d in sorted(root.glob("*/staging/*")):
        if not d.is_dir() or d.resolve() in skip:
            continue
        scope = _dir_scope(d)
        if scope is None:
            if scope_dir_fallback(d, country, commodity):
                out.append(d)
            continue
        if scope != want:
            continue
        if not include_assembled and _dir_mode(d) in _ASSEMBLED_MODES:
            continue
        out.append(d)
    return out


def load_staged_context(staging_dirs: list[str | Path]) -> dict:
    ctx = {
        "pending_values": {},   # (pid, column) -> {...}
        "concerns": {},         # pid -> [ {...} ]
        "fills": [],            # corroborated FILL records (class_out=REFS_ADDED)
        "status_changes": {},   # pid -> [ {...} ]  (ALL verdicts incl. confirm)
        "ref_work": [],         # HAS_REF / MISSING_REF units, all dirs
        "ref_counts": Counter(),
        "route_staged": {},     # pid -> {class_out, source_dir, record}
        "new_rows": [],         # staged_new.json candidates, all classes
        "new_by_matched_pid": {},
        "updates": [],          # staged_updates.json per-column changes
        "researched_pids": set(),
        "audited_pids": {},     # pid -> source_dir (any validity verdict = existence-audited)
        "dirs": [],
    }
    for d in staging_dirs:
        d = Path(d)
        label = dir_label(d)
        loaded = False
        f = d / "staged_resolutions.json"
        if f.exists():
            data = json.loads(f.read_text())
            clean_store(data)
            loaded = True
            for r in data.get("resolutions", []):
                pid = r.get("project_id", "")
                if not pid:
                    continue
                ctx["researched_pids"].add(pid)
                ci = r.get("class_in", "")
                if ci in ("HAS_REF", "MISSING_REF"):
                    rec = _with_tab({k: r.get(k, "") for k in _REF_WORK_FIELDS})
                    rec["source_dir"] = label
                    ctx["ref_work"].append(rec)
                    ctx["ref_counts"][r.get("class_out", "")] += 1
                elif ci == "FILL" and r.get("class_out") == "REFS_ADDED":
                    rec = _with_tab({k: r.get(k, "") for k in _REF_WORK_FIELDS})
                    rec["source_dir"] = label
                    ctx["fills"].append(rec)
                    for col, val in (r.get("values") or {}).items():
                        if val in (None, ""):
                            continue
                        ctx["pending_values"].setdefault((pid, col), {
                            "value": str(val), "source_dir": label,
                            "tier": r.get("tier", ""),
                            "class_out": r.get("class_out", ""),
                            "kind": "fill",
                        })
                elif ci == "STATUS" or r.get("ref_col") == "__STATUS__":
                    rec = {k: r.get(k, "") for k in _STATUS_FIELDS}
                    rec["source_dir"] = label
                    ctx["status_changes"].setdefault(pid, []).append(rec)
                    if r.get("verdict", "") in _STATUS_PENDING:
                        proposed = (r.get("proposed_status")
                                    or (r.get("values") or {}).get("Status", ""))
                        if proposed:
                            ctx["pending_values"][(pid, "Status")] = {
                                "value": str(proposed), "source_dir": label,
                                "tier": r.get("tier", ""),
                                "class_out": r.get("class_out", ""),
                                "kind": "status",
                            }
                elif ci == "VALIDITY" or r.get("ref_col") == "__VALIDITY__":
                    ctx["audited_pids"].setdefault(pid, label)
                    if r.get("concern_type", "none") == "none":
                        continue
                    ctx["concerns"].setdefault(pid, []).append({
                        "concern_type": r.get("concern_type", ""),
                        "verdict": r.get("verdict", ""),
                        "sheet_row": r.get("sheet_row", ""),
                        "pipeline_name": r.get("pipeline_name", ""),
                        "segment_name": r.get("segment_name", ""),
                        "recommendation": r.get("recommendation") or "",
                        "researcher_notes": r.get("researcher_notes") or "",
                        "proposed_refs": r.get("proposed_refs") or [],
                        "tier": r.get("tier", ""),
                        "independent": r.get("independent", ""),
                        # what the concern disputes, so a handoff packet can tint the
                        # contested cell on its paste tab and not only list the finding
                        # on the Concerns gatekeeper (build_ref_workbook._contested_cols)
                        "contested": r.get("contested") or {},
                        "promoted_from": r.get("promoted_from", ""),
                        "source_dir": label,
                    })
                elif ci == "ROUTE" or r.get("ref_col") == "__ROUTE__":
                    ctx["route_staged"][pid] = {"class_out": r.get("class_out", ""),
                                                "source_dir": label,
                                                "record": r}
        f = d / "staged_new.json"
        if f.exists():
            data = json.loads(f.read_text())
            clean_store(data)
            loaded = True
            for c in data.get("candidates", []):
                if c.get("applied"):
                    # written to the live sheet by scripts/append_new_rows.py (the candidate carries
                    # its ProjectID + sheet row); no longer pending work for any workbook or the review app
                    ctx.setdefault("new_rows_applied", []).append(dict(c, source_dir=label))
                    continue
                cand = dict(c)
                cand["source_dir"] = label
                ctx["new_rows"].append(cand)
                mpid = c.get("matched_project_id", "")
                if mpid:
                    ctx["new_by_matched_pid"].setdefault(mpid, []).append(cand)
        f = d / "staged_updates.json"
        if f.exists():
            data = json.loads(f.read_text())
            clean_store(data)
            loaded = True
            for pid, row in (data.get("rows") or {}).items():
                ctx["researched_pids"].add(pid)
                for col, ch in (row.get("changes") or {}).items():
                    rec = {"project_id": pid,
                           "pipeline_name": row.get("pipeline", ""),
                           "column": col,
                           "old": ch.get("old", ""),
                           "new": ch.get("new", ""),
                           "action": ch.get("action", ""),
                           "tier": ch.get("tier", ""),
                           "refs": ch.get("refs") or [],
                           "evidence": ch.get("evidence", ""),
                           "source_dir": label}
                    ctx["updates"].append(rec)
                    if ch.get("new") not in (None, ""):
                        ctx["pending_values"].setdefault((pid, col), {
                            "value": str(ch["new"]), "source_dir": label,
                            "tier": ch.get("tier", ""),
                            "class_out": ch.get("action", ""),
                            "kind": "update",
                        })
        if loaded:
            ctx["dirs"].append(label)
    return ctx


def load_store(country: str, commodity: str, exclude: tuple | list = ()) -> dict:
    """Convenience: discover + load in one call."""
    return load_staged_context(discover_staging_dirs(country, commodity,
                                                     exclude=exclude))


def pending_for(ctx: dict, pid: str, column: str) -> dict | None:
    """The staged pending correction for this (pid, column), or None."""
    return ctx["pending_values"].get((pid, column))


def annotate(ctx: dict, pid: str, field: str | None = None,
             kind: str | None = None) -> str:
    """'known — staged (<dir>)' when an existing packet already covers this flag,
    else ''. `field` is a sheet column (mapped to a concern_type); `kind` may name
    a concern_type directly ('existence', 'duplicate', ...), 'route', or
    'new_row_match' (a discovery candidate matched this existing row)."""
    if kind == "route":
        rs = ctx["route_staged"].get(pid)
        return f"known — staged ({rs['source_dir']}: {rs['class_out']})" if rs else ""
    if kind == "new_row_match":
        for cand in ctx["new_by_matched_pid"].get(pid, []):
            return f"known — staged ({cand['source_dir']}: matched_existing)"
        return ""
    want = kind or (_FIELD_TO_CONCERN.get(field or "", ""))
    for c in ctx["concerns"].get(pid, []):
        if not want or c["concern_type"] == want:
            return f"known — staged ({c['source_dir']}: {c['concern_type']})"
    if want == "duplicate":
        for cand in ctx["new_by_matched_pid"].get(pid, []):
            return f"known — staged ({cand['source_dir']}: matched_existing)"
    if field and (pid, field) in ctx["pending_values"]:
        pv = ctx["pending_values"][(pid, field)]
        return f"known — staged ({pv['source_dir']}: pending {pv.get('kind', 'value')})"
    return ""


def existence_note(ctx: dict, pid: str) -> str:
    """Coverage note for a row-level existence question. A staged existence/duplicate
    concern wins; otherwise ANY prior validity verdict counts as coverage (the
    deep-sweep contract audits existence first on every row), so an audited row with
    no concern reads 'audited — no existence concern' rather than re-flagging."""
    for c in ctx["concerns"].get(pid, []):
        if c["concern_type"] in ("existence", "duplicate"):
            return f"known — staged ({c['source_dir']}: {c['concern_type']})"
    src = ctx["audited_pids"].get(pid)
    return f"audited — no existence concern ({src})" if src else ""


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="smoke-test the staged store")
    ap.add_argument("--country", required=True)
    ap.add_argument("--commodity", required=True, choices=["gas", "oil"])
    ap.add_argument("--staged-dir", action="append", default=[],
                    help="explicit dirs (skips auto-discovery)")
    args = ap.parse_args()
    dirs = args.staged_dir or discover_staging_dirs(args.country, args.commodity)
    print(f"dirs: {[Path(d).name for d in dirs]}")
    ctx = load_staged_context(dirs)
    print(f"researched_pids: {len(ctx['researched_pids'])}")
    print(f"pending_values: {len(ctx['pending_values'])}")
    print(f"concern rows: {sum(len(v) for v in ctx['concerns'].values())} "
          f"across {len(ctx['concerns'])} PIDs")
    print(f"status rows: {sum(len(v) for v in ctx['status_changes'].values())} "
          f"across {len(ctx['status_changes'])} PIDs")
    print(f"ref_work: {len(ctx['ref_work'])} units; {dict(ctx['ref_counts'])}")
    print(f"route_staged: {len(ctx['route_staged'])}")
    print(f"new_rows: {len(ctx['new_rows'])} "
          f"({Counter(c.get('class', '') for c in ctx['new_rows'])})")
