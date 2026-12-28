# Liquids ownership from the GEM database

How the `Parent` and `OwnerEntityIDs` columns on the `Liquid pipelines` tab are filled, why it is done this way, what was found the first time (2026-12-28), and how to repeat it.

## Why this exists

- Both columns read a tab called `Owner/parent formatted`, which was deleted from the backend sheet by 2026-11-24. Every liquids row then showed `unknown [unknown %]` as its parent and `unknown` as its owner ID.
- The ownership team's replacement, `Ownership tracker handoff - 2026/11/24`, covers gas pipelines. Only 3 of the 2,460 liquids rows are on it.
- Baird asked on 2026-12-28 whether we could reproduce the handoff from our own database access, then approved the new tab and the formula change.

This is our own reconstruction. It is not a file from the ownership team, and the tab name says so.

## How to repeat it

Run this when owners change on liquids rows, when liquids rows are added, or when the database gains companies that were missing. The tab is a snapshot and does not update itself. A new row shows `unknown` until the next run.

1. `python scripts/build_liquids_ownership_handoff.py` reads the sheet and the database and writes two dated files in `notes/`: the handoff and the gas test. It changes nothing on the sheet.
2. Compare the gas test counts with the results below. A clear drop means the database or the sheet layout changed. Stop and find out why.
3. `python scripts/check_liquids_owner_countries.py notes/liquids-ownership-handoff-<date>.csv` lists owners whose matched company is in a different country than the pipeline. Most are normal foreign ownership. Look for a different company with the same name.
4. `python scripts/publish_liquids_ownership_handoff.py notes/liquids-ownership-handoff-<date>.csv` shows the plan. Ask Baird, then add `--apply`. It adds a new dated tab, checks it, points the formulas at it, and checks every cell. The older tab stays, so a run can be compared with the last one or undone.

To undo a run, put back the `before_formula` column of `notes/sheet-write-<date>-liquids-ownership-formulas.csv`.

The scripts need `GEM_READONLY_DB_URL`, the `gem-db-ops` repo beside this one, and a Python with `openpyxl` and `sqlalchemy`.

## The method

The rules were worked out from the 2026/11/24 gas handoff, then tested against it.

- Owners and their shares come from `Owner1` to `Owner11` on the `Pipeline operators/owners` tab.
- An owner is matched to a live company in the database by its exact name, then by an exact entry in `data/owner_gazetteer.csv`. There is no approximate matching. A name that matches no company, or more than one, stays `unknown` unless it is settled by hand below.
- Parents and their shares are the database's own `gemParentsJSON` field on the company record.
- Parent share is the owner's share times the parent's share in that owner, added up by parent, to one decimal. A missing or zero share is written `unknown %`.
- Parents are listed largest share first, unknown last.
- A company with no recorded parent is listed as its own parent.

The tab has the gas handoff's first five columns in the same order, then `Set by hand` and `Unmatched owners`.

## Test against the gas handoff (2026-12-28)

The test rebuilds the gas handoff without the hand decisions and compares it with the team's version. It covers the 4,062 of 4,628 gas rows whose owner on the sheet still matches the handoff and could be matched.

| Result | Rows |
|---|---|
| Parents and shares identical | 3,745 |
| Same parents, share or spelling differs | 90 |
| Parents differ on rows marked `Baird edited`, almost all PipeChina subsidiaries | 188 |
| Parents differ on other rows | 39 |
| Not compared: no owner on the sheet | 540 |
| Not compared: owner not matched | 26 |

Parents agree on 3,835 of 4,062 rows, about 94 percent. The 343 rows that differ or did not match are listed in `notes/liquids-ownership-handoff-2026-12-28-gas-backtest.csv`.

## Results for liquids (2026-12-28)

| Result | Rows |
|---|---|
| Every owner matched | 1,776 |
| Some owners matched | 43 |
| No owner matched | 449 |
| No owner recorded on the sheet | 192 |

- 1,552 of the 1,776 fully matched rows show a parent with no unknown in it. The other 224 are matched, but the database is missing a parent or a parent's share. Wolf Midstream is an example: its parent is known and the share is not.
- 292 owner names could not be matched. The largest are Cenit SAS (29 rows), NuStar Logistics LP (23) and Enbridge Energy LP (14). The ownership team would need to add these to the database, or tell us the name they use.
- P7996 has a typed `OwnerEntityIDs` value, "Iraq Ministry of Oil". It was left as it was.

## Decisions made by hand

These are in the constants at the top of `scripts/build_liquids_ownership_handoff.py`. Every row they touch says so in the `Set by hand` column, except the North Oil row, which is explained under `Unmatched owners`.

**PipeChina.** The database lists three subsidiaries as their own parent. The gas handoff gives the North and Southwest Pipeline companies PipeChina (E100000001595) at 100 percent, from Baird's edits. The same was done here for 39 rows: North Pipeline (E100001015449, 34 rows), Southwest Pipeline (E100001015452, 1 row) and Southwest Oil and Gas Pipeline (E100001015451, 4 rows). The last one is not on the gas handoff and was included because its name places it in the same group. The script stops if the database later gains a parent for any of them, so the hand decision can be dropped.

**Two database records with the same name.**

| Owner | Chosen | Not chosen | Why |
|---|---|---|---|
| China National Petroleum Corp (19 rows) | E100000180733 | E100000188501 | The gas handoff uses it, and it is linked to 64 plants |
| Lukoil-KaliningradMorneft LLC (3 rows) | E100001015257 | E100000192396 | It has 7 plant links and a homepage. The other record is empty |
| Japan Petroleum Exploration Co Ltd (P1009) | E100000000645 | E100000192558 | The gas handoff uses it. The other record is nearly empty |
| China Petrochemical Corp (P3688) | E100000000173 | E100000001421 | **Uncertain.** The gas handoff uses this ID as a parent and it has 42 plant links. Its Chinese name is that of the listed company Sinopec Corp, while the other record has the Chinese name of the parent group. The parent name shown is the same either way. Only the ID would change |

**North Oil Co on P5256 is left unknown.** The database has two records with this name. The one with ownership data is the Qatari company owned by QatarEnergy and TotalEnergies. P5256 is in Iraq, so its owner is taken to be the Iraqi state company, which is not in the database under that name.

## Open questions

- The ownership team should say which China Petrochemical Corp record is right and whether the duplicate records should be merged.
- P0527, a Chad oil pipeline, has PipeChina as its owner on the sheet. The cell said "PipeChina" before the spelling was standardized on 2026-10-22. A Chinese domestic network company is an unlikely owner there. Not researched, not changed.
- P6298 and P3782 are owned by "PipeChina Eastern Crude Oil Storage and Transportation Co Ltd", and P6096, P6095 and P2037 by the same name starting with "State Grid Corporation". Neither name is in the database, so these rows stay unknown.

## Files from the 2026-12-28 run

- `notes/liquids-ownership-handoff-2026-12-28.csv`: what is on the new tab.
- `notes/liquids-ownership-handoff-2026-12-28-gas-backtest.csv`: the gas test.
- `notes/liquids-ownership-handoff-2026-12-28-country-check.csv`: the country check, 97 names.
- `notes/sheet-write-2026-12-28-liquids-ownership-formulas.csv`: all 4,919 changed cells, with formula and value before and after.

The database itself was not copied, so a later run can differ because company records changed.
