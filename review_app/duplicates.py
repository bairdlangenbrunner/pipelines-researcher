"""Possible duplicate rows, staged as `duplicates.json` in a staging dir and shown on the review page's duplicates tab.

Same shape as the LNG carriers file: `{"meta": {...}, "groups": [{"id", "label", "match_keys", "why", "sources", "confidence" ("G", or "Y" for a judgment call), "calls": [...]}]}`. A call is `{"action": "delete", "row_id", "live_row", "name", "duplicate_of": [ids], "why"}` or `{"action": "keep", "row_ids": [ids], "apart_from": [ids], "why"}`, where an id is a ProjectID. Each group is one card and each call one item. Nothing here is ever pushed: a row is deleted from the sheet by hand."""
import re

# label -> the columns joined into it, for the side-by-side table
_COMPARE = {
    "segment": ("SegmentName",), "owner": ("Owner",), "start": ("StartLocation", "StartState/Province"),
    "end": ("EndLocation", "EndState/Province"), "length": ("LengthKnown", "LengthKnownUnits"),
    "diameter": ("Diameter", "DiameterUnits"), "capacity": ("Capacity", "CapacityUnits"),
    "status": ("Status",), "start_year": ("StartYear1",), "route": ("RouteAccuracy",),
}
# formula columns and bookkeeping: nothing is lost with them
_NOT_LOST = {"ProjectID", "Researcher", "LastUpdated", "Wiki", "PipelineName", "NumberOfCountries", "Parent", "OwnerEntityIDs", "StartYearEarliest",
             "CapacityBOEd", "LengthKnownKm", "LengthEstimateKm", "LengthMergedKm", "DiameterInMm", "CostUSD", "CostEuro", "CostUSDPerKm", "CostEuroPerKm",
             "StartRegion", "StartSubRegion", "EndRegion", "EndSubRegion", "AlternateRouteProjectIDs", "RouteType"}
_EMPTY = {"", "--", "no route", "nan"}
_URL = re.compile(r"https?://[^\s;]+?(?=[,;]?\s|[,;]\s*https?://|[,;]?$)")


def _plain(v):
    """A cell as it is compared and shown: `24.00` and `24` are one value."""
    v = " ".join(str(v or "").split())
    if v.lower() in _EMPTY:
        return ""
    return re.sub(r"\.0+$", "", v) if re.fullmatch(r"-?[\d,]+\.\d+", v) else v


def records(data):
    """One record per call. Raises ValueError on an action the page cannot draw."""
    for g in data.get("groups", []):
        for i, c in enumerate(g.get("calls", [])):
            if c.get("action") == "delete":
                drop, keep = [c["row_id"]], list(c.get("duplicate_of") or [])
            elif c.get("action") == "keep":
                drop, keep = [], list(c.get("row_ids") or [])
            else:
                raise ValueError(f"duplicates group {g.get('id')}: unknown action {c.get('action')!r}")
            if not keep:
                raise ValueError(f"duplicates group {g.get('id')}: call {i} names no row to keep")
            yield (drop or keep)[0], f"__DEDUPE__:{g['id']}:{i}", {
                "action": c["action"], "group": g["id"], "group_label": g.get("label") or "", "match_keys": g.get("match_keys") or [],
                "group_why": g.get("why") or "", "urls": g.get("sources") or [], "confidence": g.get("confidence") or "",
                "why": c.get("why") or "", "sheet_row": c.get("live_row"), "name": c.get("name") or "", "drop_ids": drop, "keep_ids": keep}


def _row(pid, snap, role):
    rows = snap.by_pid.get(pid) or []
    out = {"role": role, "pid": pid, "row": rows[0][0] if rows else None}
    if rows:
        r = rows[0][1]
        out["name"] = r.get("PipelineName", "")
        for k, cols in _COMPARE.items():
            vals = [_plain(r.get(c)) for c in cols]
            sep = ", " if k in ("start", "end") else " "
            out[k] = sep.join(v for v in vals if v) if vals[0] else ""
        out["owner"] = re.sub(r"(\d)\.%", r"\1%", out["owner"])       # the sheet writes a whole share as 100.%
    return out


def _loses(drop, keeps, header):
    """The values the row to delete has that no kept row has: a differing or missing value, and reference URLs found nowhere on a kept row."""
    kept_urls = {u.rstrip("/") for k in keeps for c, v in k.items() if "[ref]" in str(c) for u in _URL.findall(str(v or ""))}
    out = []
    for col in header:
        if not col or col in _NOT_LOST:
            continue
        if "[ref]" in col:
            urls = [u for u in _URL.findall(str(drop.get(col) or "")) if u.rstrip("/") not in kept_urls]
            if urls:
                out.append({"column": col, "value": "\n".join(dict.fromkeys(urls)), "kept": []})
            continue
        v, others = _plain(drop.get(col)), [_plain(k.get(col)) for k in keeps]
        if v and v.lower() not in {o.lower() for o in others}:
            out.append({"column": col, "value": v, "kept": [o for o in others if o]})
    return out


def enrich(rec, snap):
    """Fill a record with what the snapshot says today: the rows side by side, the heading, and what a deletion loses."""
    drop, keep = rec["drop_ids"], rec["keep_ids"]
    rec["compare"] = [_row(p, snap, "drop") for p in drop] + [_row(p, snap, "keep") for p in keep]
    rec["keep_rows"] = [r["row"] for r in rec["compare"] if r["role"] == "keep" and r["row"] is not None]
    gone = [r["pid"] for r in rec["compare"] if r["row"] is None]
    if gone:
        rec["backend_resolved"] = f"{', '.join(gone)} {'is' if len(gone) == 1 else 'are'} no longer in the sheet"
    if drop:
        r0 = rec["compare"][0]
        rec["drop_row"] = r0["row"]
        name = r0.get("name") or rec["name"]
        if r0.get("segment") and any(r.get("name") == name for r in rec["compare"][1:]):
            name += f", {r0['segment']}"        # both rows carry one name: the segment tells them apart
        rec["head"] = f"{drop[0]} · {name}"
        if r0["row"] is not None:
            rec["loses"] = _loses(snap.by_pid[drop[0]][0][1], [snap.by_pid[p][0][1] for p in keep if snap.by_pid.get(p)], snap.header)
    else:
        rec["head"] = " and ".join(keep)
    return rec


def card_fields(entries, snap):
    """name, country and the sheet rows of a duplicates card, from every ProjectID its calls name."""
    pids = list(dict.fromkeys(p for e in entries for p in e.rec["drop_ids"] + e.rec["keep_ids"]))
    rows = [row for p in pids for row in snap.by_pid.get(p, [])]
    countries = dict.fromkeys(c.strip() for _, r in rows for c in (r.get("CountriesOrAreas") or "").split(",") if c.strip())
    return {"pids": pids, "rows": rows, "name": entries[0].rec["group_label"], "country": ", ".join(countries)}


def covers(rec, pid, groups):
    """Whether a concern is the same question as a staged group: a duplicate concern on one of its rows that names another of them."""
    if rec.get("concern_type") != "duplicate":
        return False
    named = set(re.findall(r"P\d{4,}", str(rec)))
    return any(pid in g and (g - {pid}) & named for g in groups)
