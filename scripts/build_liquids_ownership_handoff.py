"""Build an ownership handoff for the Liquid pipelines tab from the GEM database, in the layout of the team's gas handoff tab.

    python scripts/build_liquids_ownership_handoff.py            # backtest on gas, then write the liquids CSV. Local file only.

Read-only: the sheet through gws-gem, the database through GEM_READONLY_DB_URL. Owners come from Owner1..Owner11 on the operators/owners tab.
Each owner name is matched exactly to a live database company (display name, then an exact name in data/owner_gazetteer.csv). Parents and shares are the database's own `gemParentsJSON`.
Rules worked out from the 2026/11/24 gas handoff: share = owner share x parent share, one decimal; a zero or missing share is "unknown"; largest share first, unknowns last; an owner with no recorded parent is its own parent.
NAME_RULING, NOT_THIS_COMPANY and PARENT_RULING are the hand decisions; the backtest runs without them.
Method, results and how to repeat it: docs/liquids/ownership_handoff.md. Publish with publish_liquids_ownership_handoff.py.
The backtest compares gas rows whose owner in the sheet still equals the handoff's owner."""
import csv, json, re, sys, unicodedata
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT.parent / "gem-db-ops")]
from append_new_rows import OO_TITLE, get_range, meta
from gem_query import build_engine, get_database_url
from sqlalchemy import text

HANDOFF = "Ownership tracker handoff - 2026/11/24"
SQL = '''select c.id, c.name, l.type, c."gemParentsJSON", c."mergedInto" from company c
         left join legal_entity_type l on l.id = c."legalEntityType_id" where not coalesce(c.deleted, false)'''
# Settled by hand 2026-12-28 (docs/liquids/ownership_handoff.md). Two live database records share each of these names.
NAME_RULING = {"China National Petroleum Corp": 100000180733, "China Petrochemical Corp": 100000000173, "Japan Petroleum Exploration Co Ltd": 100000000645,
               "Lukoil-KaliningradMorneft LLC": 100001015257}
NOT_THIS_COMPANY = {"North Oil Co": "the database only has the Qatari company, this owner is Iraqi"}
# PipeChina subsidiaries the database lists as their own parent. The gas handoff gives them PipeChina at 100% (Baird's edits there).
PIPECHINA = 100000001595
PARENT_RULING = {100001015449: PIPECHINA, 100001015451: PIPECHINA, 100001015452: PIPECHINA}
norm = lambda s: re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s))).strip().casefold()
js = lambda x: (json.loads(x) if isinstance(x, str) and x.strip() else x) or []


def shown(share, d=1):
    if share is None: return "unknown %"
    q = Decimal(str(share)).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP)
    return "unknown %" if q == 0 else f"{q:.2f}%"


def load_db():
    with build_engine(get_database_url(), 60000).connect() as c:
        co = {r[0]: r for r in c.execute(text(SQL)).fetchall()}
    disp = {i: " ".join(x.strip() for x in (r[1], r[2]) if x and x.strip()) for i, r in co.items()}
    by = defaultdict(set)
    for i, n in disp.items(): by[norm(n)].add(i)
    alias = defaultdict(set)
    for r in csv.DictReader(open(ROOT / "data/owner_gazetteer.csv", encoding="utf-8-sig")):
        if re.fullmatch(r"E\d+", r["entity_id"] or "") and int(r["entity_id"][1:]) in co: alias[norm(r["name"])].add(int(r["entity_id"][1:]))
    return co, disp, by, alias


def match(name, by, alias, co):
    for table in (by, alias):
        ids = table.get(norm(name), set())
        ids = {i for i in ids if not co[i][4]} or ids      # a surviving record before a merged one
        if len(ids) == 1: return next(iter(ids)), ""
        if len(ids) > 1: return None, "more than one company has this name"
    return None, "no company with this name"


def owners(row, hdr):
    out = []
    for n in range(1, 12):
        i = hdr.index(f"Owner{n}"); name = str(row[i]).strip() if len(row) > i else ""
        if not name or name in ("--",) or name.lower().startswith("unknown"): continue
        s = row[i + 1] if len(row) > i + 1 else ""
        try: s = float(str(s).replace("%", "")) * (1 if "%" in str(s) else 100)
        except ValueError: s = None
        out.append((name, s or None))
    return out


def build(ow, db, rulings=True):
    """-> (OwnerString, ParentString, OwnerIDs, ParentIDs, problems, hand-set notes)"""
    co, disp, by, alias = db
    ow = [(n, 100.0 if len(ow) == 1 and s is None else s) for n, s in ow]
    tot, ids, names, prob, hand = {}, [], [], [], []
    for n, s in ow:
        i, why = match(n, by, alias, co)
        if rulings and n in NOT_THIS_COMPANY: i, why = None, NOT_THIS_COMPANY[n]
        elif rulings and i is None and n in NAME_RULING:
            i = NAME_RULING[n]; hand.append(f"{n}: chose E{i} of two records with this name")
        if i is None:
            prob.append(f"{n}: {why}"); ids.append("unknown"); names.append(n); continue
        ids.append(f"E{i}"); names.append(disp[i])
        plist = js(co[i][3]) or [{"id": i, "share": 100}]
        if rulings and i in PARENT_RULING:
            assert [int(str(p["id"]).lstrip("E")) for p in plist] == [i], f"{n} now has a parent in the database; drop its ruling"
            plist = [{"id": PARENT_RULING[i], "share": 100}]; hand.append(f"{n}: parent set to PipeChina, as on the gas handoff")
        for p in plist:
            k = int(str(p["id"]).lstrip("E")); a = None if s is None else s * float(p.get("share") or 0) / 100
            tot[k] = None if a is None and tot.get(k) is None else (tot.get(k) or 0) + (a or 0)
    par = sorted(tot, key=lambda k: (-(round(tot[k] or 0, 1)), disp.get(k, "").casefold()))
    os_ = "; ".join(f"{n} [{shown(s, 2)}]" for n, (_, s) in zip(names, ow))
    ps = "; ".join(f"{disp.get(k, 'E%d' % k)} [{shown(tot[k])}]" for k in par)
    if prob: ps = "; ".join(x for x in (ps, "unknown [unknown %]") if x)
    return os_, ps, "; ".join(ids), "; ".join([f"E{k}" for k in par] + (["unknown"] if prob else [])), prob, "; ".join(hand)


def main():
    m, db = meta(), load_db()
    oo = get_range(f"'{OO_TITLE}'!A2:AR{m[OO_TITLE]['rowCount']}", "UNFORMATTED_VALUE"); oh = oo[0]; pi = oh.index("ProjectID")
    O = {r[pi]: owners(r, oh) for r in oo[1:] if len(r) > pi and r[pi]}
    H = {r[0]: r + [""] * (6 - len(r)) for r in get_range(f"'{HANDOFF}'!A2:F{m[HANDOFF]['rowCount']}", "UNFORMATTED_VALUE") if r}
    st, miss = Counter(), []
    for p, r in H.items():
        if not O.get(p): st["no owner in the sheet"] += 1; continue
        o, ps, oi, pid, prob, _ = build(O[p], db, rulings=False)
        if set(oi.split("; ")) != set(r[3].split("; ")): st["owner not matched" if prob else "owner differs from the handoff"] += 1; miss.append(("owner", p, o, r[1], prob)); continue
        same = set(pid.split("; ")) == set(r[4].split("; "))
        k = "parents and shares identical" if set(ps.split("; ")) == set(r[2].split("; ")) else "parents identical, shares or spelling differ" if same else "parents differ" + (" (hand edited in the handoff)" if str(r[5]).strip() else "")
        st[k] += 1
        if "identical" not in k or "differ" in k: miss.append((k, p, o, ps, r[2]))
    print("BACKTEST gas", len(H), json.dumps(st, indent=1))
    w = csv.writer(open(ROOT / f"notes/liquids-ownership-handoff-{date.today()}-gas-backtest.csv", "w", newline="")); w.writerow(["result", "ProjectID", "owner", "ours", "handoff"]); w.writerows(miss)
    liq = get_range(f"'Liquid pipelines'!F4:F{m['Liquid pipelines']['rowCount']}")
    st, un, rows = Counter(), Counter(), []
    for (p,) in (r for r in liq if r):
        if not O.get(p): st["no owner recorded"] += 1; rows.append([p, "unknown [unknown %]", "unknown [unknown %]", "unknown", "unknown", "", "no owner recorded"]); continue
        o, ps, oi, pid, prob, hand = build(O[p], db)
        st["complete" if not prob else "some owners matched" if len(prob) < len(O[p]) else "no owner matched"] += 1
        for x in prob: un[x] += 1
        rows.append([p, o, ps, oi, pid, hand, "; ".join(prob)])
    out = ROOT / f"notes/liquids-ownership-handoff-{date.today()}.csv"
    w = csv.writer(open(out, "w", newline="", encoding="utf-8")); w.writerow(["ProjectID", "OwnerString", "ParentString", "OwnerEntityIDString", "ParentEntityIDString", "Set by hand", "Unmatched owners"]); w.writerows(rows)
    print("LIQUIDS", len(rows), json.dumps(st, indent=1)); print("unmatched names", len(un), un.most_common(20)); print(out)


if __name__ == "__main__":
    main()
