"""List liquids owners whose matched database company sits in a different country than the pipeline, to catch a match to the wrong company of the same name.

    python scripts/check_liquids_owner_countries.py notes/liquids-ownership-handoff-YYYY-MM-DD.csv

Read-only. Most lines are normal foreign ownership; read the list for names that could be a different company. Writes <input>-country-check.csv.
Method: docs/liquids/ownership_handoff.md."""
import csv, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from append_new_rows import get_range, meta
LIQUIDS_TITLE = "Liquid pipelines"
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gem-db-ops"))
from gem_query import build_engine, get_database_url
from sqlalchemy import text

src = Path(sys.argv[1])
with build_engine(get_database_url(), 60000).connect() as c:
    C = {r[0]: {z for z in r[1:] if z} for r in c.execute(text('select c.id, a."gemName", b."gemName" from company c left join country a on a.id=c.country_id left join country b on b.id=c.headquarters_country_id'))}
L = get_range(f"'{LIQUIDS_TITLE}'!A3:V{meta()[LIQUIDS_TITLE]['rowCount']}", "FORMATTED_VALUE"); h = L[0]
P, K = h.index("ProjectID"), h.index("CountriesOrAreas")
where = {r[P]: r[K] for r in L[1:] if len(r) > K}
g, n = defaultdict(list), 0
for x in csv.DictReader(open(src, encoding="utf-8")):
    for o, i in zip(x["OwnerString"].split("; "), x["OwnerEntityIDString"].split("; ")):
        if not i.startswith("E"): continue
        n += 1; cs = C[int(i[1:])]; w = where.get(x["ProjectID"], "")
        if not any(z in w for z in cs): g[(o.split(" [")[0], i, "; ".join(sorted(cs)) or "no country recorded")].append(f"{x['ProjectID']} ({w})")
out = src.with_name(src.stem + "-country-check.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["Owner", "Matched entity", "Company country in the database", "Rows", "Pipelines"])
    w.writerows([*k, len(v), "; ".join(v)] for k, v in sorted(g.items()))
print(n, "owner matches;", len(g), "names to read;", out)
