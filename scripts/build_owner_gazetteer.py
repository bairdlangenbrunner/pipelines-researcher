#!/usr/bin/env python3
"""Rebuild the owner-name gazetteer the styler matches against (`scripts/entity_style.py`).

The ownership team's official export wins (Baird 2026-11-24): the newest
`Ownership tracker handoff - YYYY/MM/DD` tab of our backend sheet links each ProjectID to its
owners and parents by entity ID, and the spelling it gives an entity ID replaces the database
display name for that entity everywhere in the gazetteer (aliases included), kind `export`.
Entities the export does not list come from the GEM entity database (the read-only Postgres
`company` table) through `../gem-db-ops/gem_entities.py`. Each live entity gives:

  - its display name (`name` + legal entity type, e.g. `Vår Energi ASA`), kind `entity`;
  - one lookup row per `nameOther` alias (`[former]` names included), abbreviation and
    local-script name, kinds `alias` / `abbr` / `local`, whose `name` is the entity's
    display name, so the styler adopts the team's current spelling.

Held back, so the styler never moves an owner to a different company: a merged entity's
aliases (its own display name stays; following `mergedInto` would change the owner), an
alias or abbreviation two entities share, one that is another entity's display name, an
entity marked `[TO BE DELETED]`, and the names in `DB_ALIAS_HOLD`.

The team-maintained `Owner/parent formatted` tab of our backend sheet is still read, only to
seed `owner_aliases.json` (below). And the legal-forms list (sheet
1XieqEs3A9tKOFo7eRQIJFAIrMllkA3NtKDxWKNBcbpI, tab `list of types`): the `sp` column is the
team's canonical spelling of each form.

Outputs (tracked, so every session styles against the same list):
  data/owner_gazetteer.csv   one row per (name, entity_id): name, name_norm, entity_id,
                             kinds, n_rows
  data/legal_forms.csv       the team's list verbatim (sp, Meaning, Notes, Sources, Countries)
  data/owner_aliases.json    SEEDED only when absent (or with --seed-aliases, into a sibling
                             *.seed.json for review): raw owner spelling -> styled parent
                             pairs from the `Owner/parent formatted` tab that look like the
                             SAME entity (fuzzy >= 80 or acronym-of-initials). Hand-confirm
                             before the styler adopts them — see docs/reference/owner_style.md.

Needs `GEM_READONLY_DB_URL`. Reads the sheets read-only through ../gem-db-ops/gem_sheets.py
(`gws-gem`), caching the raw pulls in the gitignored work/own/ dir; --no-refresh reuses the
sheet cache (the database is always read live).

    python scripts/build_owner_gazetteer.py            # refresh pulls + rebuild
    python scripts/build_owner_gazetteer.py --no-refresh
    python scripts/build_owner_gazetteer.py --seed-aliases   # also write owner_aliases.seed.json
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from normalize import normalize_name  # noqa: E402
from paths import db_ops_repo, repo_root, work_dir  # noqa: E402

LEGAL_FORMS_KEY = "1XieqEs3A9tKOFo7eRQIJFAIrMllkA3NtKDxWKNBcbpI"
LEGAL_FORMS_TAB = "list of types"
OWNER_PARENT_TAB = "Owner/parent formatted"
EXPORT_TAB_RE = re.compile(r"^Ownership tracker handoff - (\d{4})/(\d{2})/(\d{2})$")
EXPORT_BOOST = 1000     # an export spelling outranks every database row under the same name

DATA = repo_root() / "data"
GAZETTEER_CSV = DATA / "owner_gazetteer.csv"
LEGAL_FORMS_CSV = DATA / "legal_forms.csv"
ALIASES_JSON = DATA / "owner_aliases.json"

SENTINELS = {"unknown", "small shareholder(s)", "natural person(s)", "other", "others", "various"}
# database aliases that point at the wrong company for our owners (Baird 2026-11-23)
DB_ALIAS_HOLD = {
    "naturgy": "abbreviation of Naturgy Chile Gas Natural SA, not the Medgaz / Gasoducto del Pacifico owner",
    "caltex": "alias of Chevron Australia Downstream Pty Ltd; the Sydney-Newcastle owner was Caltex Australia, now Ampol",
    "south stream bv": "alias of Eni JPDA 11-106 BV; the South Stream pipeline company is South Stream Transport BV",
}
_PCT = re.compile(r"\s*\[[^\]]*\]\s*$")


def _sheets():
    sys.path.insert(0, str(db_ops_repo()))
    import gem_sheets as G  # noqa: E402
    return G


def _pull(title: str, key: str, cache: Path, refresh: bool) -> list[list[str]]:
    if cache.exists() and not refresh:
        with cache.open(newline="", encoding="utf-8") as fh:
            return list(csv.reader(fh))
    G = _sheets()
    try:
        vals = G.read_tab_values(title, key)
    except G.SheetsError:
        # the `Owner/parent formatted` tab left the backend sheet by 2026-11-24; keep the last
        # pull rather than fail the whole rebuild over a retired tab
        if not cache.exists():
            raise
        print(f"note: tab {title!r} is not in the sheet; using the cached copy {cache.name}", file=sys.stderr)
        with cache.open(newline="", encoding="utf-8") as fh:
            return list(csv.reader(fh))
    width = max(len(r) for r in vals)
    vals = [r + [""] * (width - len(r)) for r in vals]
    with cache.open("w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(vals)
    return vals


def _strip_pct(name: str) -> str:
    return _PCT.sub("", name or "").strip()


def build(refresh: bool, seed_aliases: bool) -> dict:
    cache = work_dir() / "own"
    cache.mkdir(exist_ok=True)

    # (name, id) -> {kinds: Counter, n: int}
    gaz: dict[tuple[str, str], dict] = collections.defaultdict(
        lambda: {"kinds": collections.Counter(), "n": 0})   # (name, id, name_norm) -> ...

    alias_key: dict[tuple[str, str, str], str] = {}

    # 0. the official ownership export: entity id -> the export's spelling
    export_tab, export_name, export_other = official_export(cache, refresh)

    def add(name: str, eid: str, kind: str, n: int = 1, norm: str = "") -> None:
        name = (name or "").strip()
        if not name or name in ("--", "—"):
            return
        eid = (eid or "").strip()
        if eid and not re.fullmatch(r"E\d{9,}", eid):
            eid = ""
        if eid in export_name:
            name = export_name[eid]
        g = gaz[(name, eid, norm or normalize_name(name))]
        g["kinds"][kind] += 1
        g["n"] += n

    # 1. the entity database
    sys.path.insert(0, str(db_ops_repo()))
    import gem_entities as E  # noqa: E402
    from gem_query import build_engine, get_database_url  # noqa: E402
    ents = [e for e in E.fetch_entities(build_engine(get_database_url(), 300000))
            if e["display_name"] and "TO BE DELETED" not in e["display_name"].upper()]
    display = collections.defaultdict(set)
    for e in ents:
        display[normalize_name(e["display_name"])].add(e["entity_id"])
        # the database holds duplicate entities under one name in two spellings (287 on 2026-11-24:
        # an empty `LUKOIL-Kaliningradmorneft LLC` beside the full `Lukoil-KaliningradMorneft LLC`);
        # weight each by how complete its record is, so the styler adopts the full one, not the
        # one that sorts first
        full = sum(bool(e.get(k)) for k in ("country", "hq_country", "name_local", "abbreviation",
                                            "name_other", "gem_parents", "homepage"))
        add(e["display_name"], e["entity_id"], "entity", n=1 + full)
    alias_ids: dict[str, set] = collections.defaultdict(set)
    alias_rows: list[tuple[str, dict, str]] = []
    for e in ents:
        if e["merged_into"]:
            continue
        cands = [(_strip_pct(a), "alias") for a in e["name_other"]]
        cands += [(e["abbreviation"], "abbr"), (e["name_local"], "local")]
        for a, kind in cands:
            k = normalize_name(a or "")
            if not k or k == normalize_name(e["display_name"]):
                continue
            alias_ids[k].add(e["entity_id"])
            alias_rows.append((k, e, kind))
    held = collections.Counter()
    for k, e, kind in alias_rows:
        if k in DB_ALIAS_HOLD or k in SENTINELS:
            held["hold"] += 1
        elif k in display:
            held["is_another_display_name"] += 1
        elif len(alias_ids[k]) > 1:
            held["shared"] += 1
        else:
            alias_key[(e["display_name"], e["entity_id"], k)] = kind
    for (name, eid, k), kind in alias_key.items():
        add(name, eid, kind, norm=k)
    for eid, name in export_name.items():
        add(name, eid, "export", n=EXPORT_BOOST)
    # a second spelling the export gives the same entity on some rows (P8150's
    # `CenterPoint Energy Gas Transmission Company LLC` under Enable's id) is the export's
    # spelling too: an exact entry of its own, so a cell that matches it is never re-spelled
    for eid, name in export_other:
        g = gaz[(name, eid, normalize_name(name))]
        g["kinds"]["export"] += 1
        g["n"] += EXPORT_BOOST

    # 2. Owner/parent formatted tab (our backend sheet)
    G = _sheets()
    opf = _pull(OWNER_PARENT_TAB, G.PIPELINES_SHEET_KEY, cache / "owner_parent_formatted.csv", refresh)
    pairs = collections.Counter()           # (raw owner, styled parent) -> rows
    for r in opf[1:]:
        if len(r) < 4:
            continue
        owners = [_strip_pct(x) for x in (r[1] or "").split(";") if x.strip()]
        parents = [_strip_pct(x) for x in (r[2] or "").split(";") if x.strip()]
        if len(owners) == len(parents):
            for o, p in zip(owners, parents):
                if o and p and o.lower() not in SENTINELS and p.lower() not in SENTINELS:
                    pairs[(o, p)] += 1

    # 4. legal forms
    lf = _pull(LEGAL_FORMS_TAB, LEGAL_FORMS_KEY, cache / "legal_forms.csv", refresh)
    with LEGAL_FORMS_CSV.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        for r in lf:
            if any(c.strip() for c in r):
                w.writerow([c.strip() for c in r[:5]])

    # write gazetteer
    out_rows = []
    for (name, eid, nn), g in gaz.items():
        if name.lower() in SENTINELS:
            continue
        out_rows.append({
            "name": name, "name_norm": nn, "entity_id": eid,
            "kinds": "|".join(sorted(g["kinds"])), "n_rows": g["n"],
        })
    out_rows.sort(key=lambda d: (d["name_norm"], d["entity_id"]))
    with GAZETTEER_CSV.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["name", "name_norm", "entity_id", "kinds", "n_rows"])
        w.writeheader()
        w.writerows(out_rows)

    # alias seed
    seed = seed_from_pairs(pairs, out_rows)
    target = None
    if seed_aliases:
        target = ALIASES_JSON.with_suffix(".seed.json")
    elif not ALIASES_JSON.exists():
        target = ALIASES_JSON
    if target:
        target.write_text(json.dumps(seed, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    return {"gazetteer_rows": len(out_rows),
            "export_tab": export_tab, "export_entities": len(export_name),
            "entities": len(ents),
            "alias_rows": len(alias_key),
            "aliases_held": dict(held),
            "with_entity_id": sum(1 for r in out_rows if r["entity_id"]),
            "legal_forms": max(len(lf) - 1, 0),
            "owner_parent_pairs": len(pairs),
            "alias_seed_entries": len(seed["entities"]),
            "alias_seed_written_to": str(target) if target else None}


def official_export(cache: Path, refresh: bool) -> tuple[str, dict[str, str], list[tuple[str, str]]]:
    """(tab title, {entity id: spelling}, [(entity id, other spelling)]) from the newest
    `Ownership tracker handoff` tab. Owner and parent strings pair positionally with their
    entity-ID strings; a row whose counts differ is skipped. An id spelled two ways keeps the
    more frequent spelling as its main one; the others come back as the third item."""
    G = _sheets()
    tabs = [t["title"] for t in G.list_tabs(G.PIPELINES_SHEET_KEY) if EXPORT_TAB_RE.match(t["title"])]
    if not tabs:
        sys.exit("no `Ownership tracker handoff - YYYY/MM/DD` tab in the backend sheet")
    title = max(tabs, key=lambda t: EXPORT_TAB_RE.match(t).groups())
    stamp = "".join(EXPORT_TAB_RE.match(title).groups())
    vals = _pull(title, G.PIPELINES_SHEET_KEY, cache / f"ownership_export_{stamp}.csv", refresh)
    hdr = vals[0]
    pairs = [(hdr.index(n), hdr.index(i)) for n, i in (("OwnerString", "OwnerEntityIDString"),
                                                       ("ParentString", "ParentEntityIDString"))]
    seen: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for r in vals[1:]:
        for ni, ii in pairs:
            names = [_strip_pct(x) for x in (r[ni] or "").split(";") if x.strip()]
            ids = [x.strip() for x in (r[ii] or "").split(";") if x.strip()]
            if len(names) != len(ids):
                continue
            for n, i in zip(names, ids):
                if n and re.fullmatch(r"E\d{9,}", i):
                    seen[i][n] += 1
    main = {i: c.most_common(1)[0][0] for i, c in seen.items()}
    other = [(i, n) for i, c in seen.items() for n in c if n != main[i]]
    return title, main, other


def _initials(name: str) -> str:
    return "".join(w[0] for w in re.findall(r"[A-Za-z0-9]+", name)).lower()


def seed_from_pairs(pairs: collections.Counter, gaz_rows: list[dict]) -> dict:
    """Owner-spelling -> parent-spelling pairs that look like ONE entity, as alias seeds.

    Kept when the two normalize to the same thing, fuzz >= 80, or the owner side is a
    short acronym of the parent's initials. Everything a seed proposes is `status: "seed"`:
    the styler adopts only `confirmed` entries (a subsidiary that happens to resemble its
    parent must never be flattened up — the SPV ruling, gem_schema.md)."""
    from rapidfuzz import fuzz
    by_name = collections.defaultdict(set)
    for r in gaz_rows:
        if r["entity_id"]:
            by_name[r["name"]].add(r["entity_id"])
    ent: dict[str, dict] = {}
    for (o, p), n in sorted(pairs.items(), key=lambda kv: -kv[1]):
        if o == p:
            continue
        no, np_ = normalize_name(o), normalize_name(p)
        same_norm = no == np_
        score = fuzz.token_set_ratio(no, np_)
        acro = re.fullmatch(r"[A-Z][A-Z0-9&.\-]{1,11}", o) and (
            o.replace(".", "").replace("&", "").lower() in _initials(p)
            or _initials(p).startswith(o.replace(".", "").lower()[:3]))
        paren = re.search(r"\(([A-Z0-9&.\-]{2,12})\)\s*$", o)
        if not (same_norm or score >= 80 or acro or (paren and normalize_name(o[:paren.start()]) == np_)):
            continue
        e = ent.setdefault(p, {"canonical": p, "entity_ids": sorted(by_name.get(p, ())),
                               "aliases": [], "status": "seed", "evidence": []})
        if o not in e["aliases"]:
            e["aliases"].append(o)
        if paren and paren.group(1) not in e["aliases"]:
            e["aliases"].append(paren.group(1))
        e["evidence"].append(f"Owner/parent formatted: {o!r} -> {p!r} on {n} row(s), fuzz {score:.0f}")
    return {
        "_doc": ("canonical owner name (ownership-team style) -> alternate spellings and "
                 "abbreviations. The styler adopts an alias only when status == 'confirmed'; "
                 "'seed' entries are proposals from build_owner_gazetteer.py and surface as "
                 "candidates to flag, never to adopt. Rules: docs/reference/owner_style.md."),
        "entities": sorted(ent.values(), key=lambda e: e["canonical"].lower()),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-refresh", action="store_true", help="reuse work/own/ pulls")
    ap.add_argument("--seed-aliases", action="store_true",
                    help="write data/owner_aliases.seed.json for review (never overwrites the live file)")
    a = ap.parse_args()
    out = build(refresh=not a.no_refresh, seed_aliases=a.seed_aliases)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
