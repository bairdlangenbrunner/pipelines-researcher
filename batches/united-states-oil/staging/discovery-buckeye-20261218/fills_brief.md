# Brief: fills pass on the 8 Buckeye new rows (2026-12-18)

Repo root: the pipelines-researcher checkout. Batch dir: `batches/united-states-oil/staging/discovery-buckeye-20261218/`.

The 8 rows are already staged in `staged_new.json` (one candidate per slug; read your rows' `values`, `refs` and `researcher_notes` first). They have Status, Fuel, names, endpoints, length and owner. This pass fills EVERY other column a source supports. Read `brief.md` in the same folder: its rules (read every page in full with `scripts/fetch.py --text`, run `scripts/url_verifier.py`, the Wayback ladder for blocked pages, never GEM, banned hosts, original units, owner = lowest-level holder, notes style) all apply here. Also `docs/liquids/brief_addendum.md`.

## Columns you owe, per row

Each ends either filled with a value and a ref that states it, or listed in `unresolved` with what you searched. Do not skip any.

1. `PipelineType [ref]`: the value `transmission` is staged with no ref. Cite a page that describes this line carrying products from refineries or receipt points to terminals or other pipelines (a Buckeye 10-K paragraph or the system page is fine).
2. `Operator` + `Operator [ref]`: the company that operates the line (for example Buckeye operates West Shore for West Shore Pipe Line Company). Use the operating company's name as the source writes it with its legal form ("Buckeye Partners LP", "Buckeye Pipe Line Company LP"). PHMSA operator records, tariffs ("issued by"), 10-Ks.
3. `Capacity` + `CapacityUnits` + `Capacity [ref]`: second try. Leads: FERC rate-case orders and testimony for Buckeye, Wood River, West Shore (eLibrary; orders often state capacity in b/d); open-season and expansion announcements (for example the 2016 Michigan-Ohio expansion to Pittsburgh); EIA's transportation fuels market studies: "PADD 1 (East Coast) Transportation Fuels Markets" (2016?) and "PADDs 2 and 4" (2017, already used for West Shore); state siting or environmental filings; trade press (OGJ, Argus, Reuters). Shipments or throughput are NOT capacity: give them in the note only, saying what they are.
4. `Diameter` + `DiameterUnits` + `Diameter [ref]`: same leads, plus PHMSA and NTSB accident and enforcement records naming the line, and state spill records. Several sizes go comma-separated.
5. `Pressure` + `PressureUnits` + `Pressure [ref]`: maximum operating pressure only, as stated. PHMSA enforcement (consent agreements, warning letters) and NTSB reports sometimes state MOP. Expect it blank.
6. `StartYear1` (+ `StartMonth1` as an integer 1-12) + `Start [ref]`: the year the line (or its main part) entered service. Sources: Buckeye's history page (https://www.buckeye.com/who-we-are/history), company histories, old newspapers, state records. A purchase year is not a start year.
7. `ProposalYear`/`ProposalMonth` + `Proposal [ref]`, `ConstructionYear`/`ConstructionMonth` + `Construction [ref]`: when the line was proposed and when construction started, if any source states it. Historical lines often have none; say what you looked at.
8. `StartPrefecture/District` and `EndPrefecture/District`: the county (US) of the start and end points, from a source naming the place's county, or from the named place when the place is unambiguous (Bangor is in Penobscot County, Maine). Cite in `StartLocation [ref]` / `EndLocation [ref]` (append to the existing list). For a row with a blank end point, fill `EndLocation` + `EndState/Province` only if a source names a single terminus.
9. `Background` + `Background [ref]`: two to four plain sentences of history and role from the sources you read (built when and by whom, bought by Buckeye when, what it serves). Every fact in it must be in the cited pages.
10. `Cost` + `CostUnits` + `Cost [ref]`, `FIDStatus` + `FIDYear` + `FID [ref]`: only if a source states the build cost or decision. Full currency units (`5100000000`), `CostUnits` = `USD`. Expect blank for old lines; say so.
11. `Opposition` + `Opposition [ref]`: `yes` only if a source documents organized opposition to this line. Otherwise leave blank and say nothing was found.
12. Expansions: list any expansion, reversal or new segment of this line with its year and source under `expansions` in your output (for example Laurel's reversal is its own row in GEM). Do NOT put them in StartYear2/StartYear3; I will decide whether each becomes its own row.

Skip entirely: formula and computed columns, ProjectID, Researcher, LastUpdated, Wiki, Parent, OwnerEntityIDs, Delayed/Shelved/Cancelled/Stop columns (these lines are operating), OtherLanguage*, FuelSource, route columns, EuropeTracker, PCI*, ESJNotes, OPEC, AssociatedEthyleneCrackerRMI, AlternateRouteProjectIDs.

**Never change a value already staged.** If a source contradicts one (a different length, owner or start year), put it under `conflicts` with the source; do not edit it.

## Output

One file per row, `fills/<slug>.json`:

```json
{"slug": "maine",
 "values": {"Operator": "", "Capacity": "", "CapacityUnits": "", "StartYear1": "", "Background": "", "...": ""},
 "refs": {"PipelineType [ref]": ["url"], "Operator [ref]": ["url"], "...": []},
 "verifications": [{"url": "", "ok": true, "contains_value": true, "name_found": true, "note": "what you checked for and found"}],
 "notes_add": "plain sentences to append to the row's note: what each new value is and where it came from, what was searched and not found",
 "unresolved": [{"column": "Pressure", "searched": "..."}],
 "conflicts": [{"column": "", "staged": "", "source_says": "", "url": ""}],
 "expansions": [{"what": "", "year": "", "url": ""}]
}
```

Only new values go in `values` (never repeat a staged one). Every value has a ref that states it; every ref has a value. Write only your `fills/<slug>.json` files; never touch staged_new.json, Google Sheets or anything external. Keep to about 30 web searches per row.

Finish with a short summary per row: what you filled with which URL, what stayed unresolved, any conflicts and expansions.
