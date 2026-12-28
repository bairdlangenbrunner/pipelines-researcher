# Controlled-vocabulary casing (locked)

Casing is **locked** and inconsistent across fields — some are lowercase, some
Title Case. Match it exactly. **When in doubt, pull a real row from the live sheet
and copy the exact string** (`scripts/refresh_csvs.sh`, then `pd.read_csv(path,
header=2)`); never assume Title Case or ALL CAPS for a dropdown field.

These vocabularies are the source of truth for `normalize.py`'s `status_map`
targets and for QC enum checks (`build_qc_workbook.py`). A reference dataset's own
status/type strings are mapped *into* these via its manifest `status_map`.

## lowercase fields

| Field | Allowed values |
|---|---|
| `Status` | `operating`, `proposed`, `construction`, `shelved`, `cancelled`, `idled`, `mothballed`, `retired` — **plus `N/A`, which is an EXCLUSION MARKER, not a status** (see below) |
| `RouteAccuracy` | `high`, `medium`, `low`, `no route` — **plus** two parenthetical values written exactly like that: `very high (within meters)` and `very low (straight line/schematic)`. **Unbuilt rows cap at `medium`** — see below |
| `PipelineType` | `transmission`, `gathering`, `distribution`, or a combination of two (`both transmission and gathering`, `both transmission and distribution`) | Baird 2026-10-14: never add a new type. `lateral`, `expansion`, `interstate`, `intrastate`, `pipeline` and `natural gas` are not types (a lateral is `transmission`); `check_shard_coverage.py` blocks them unless equal to the sheet's own value |

### `Status` is mandatory on every suggested new row (Baird 2026-10-20)

A new row is never suggested, staged or appended without a controlled-vocabulary `Status` and its `Status [ref]`. If the status cannot be settled from the evidence, ask Baird to look; never leave it blank and never guess. (P8094 reached the sheet with a blank status.)

### `Status = N/A` means "do not research this row"

`N/A` (capitalized exactly like that) is Baird's marker for a row that should not be
researched and does not belong in the database — 8 gas / 3 oil rows today. It is **not**
the same as a blank `Status`, which is simply an unfilled cell.

- **Every research scope excludes it.** `build_ref_worklist.py` drops `N/A` rows before
  any other filter, including before the `--include-pids` union, so no sweep leg can pick
  one up. If you scope a batch by hand, exclude them yourself.
- **Discovery and reconciliation must KEEP them in the match roster.** The row is still a
  recorded pipeline; drop it from the roster and the same line comes back as a false
  Addition or discovery candidate.
- **The loader used to destroy this value.** `pd.read_csv` parses the literal string
  `N/A` as NaN by default, so an `N/A` row read as blank-status and fell silently into
  every status-filtered slice. Read tracker CSVs with **`keep_default_na=False,
  na_values=[]`** — see `gem_schema.md`.

## The remaining vocab fields

**Corrected 2026-08-07.** This table previously called these "Title Case fields" and
gave `Presumed` / `Confirmed` / `Yes`. That was wrong on both counts — re-derived from
the live gas and oil tabs, the columns are lowercase, and the shelved/cancelled value is
the word **`inferred`**, not `Presumed`, which appears nowhere in either tracker.
`FIDStatus` is the only genuinely capitalized one.

| Field | Allowed values | Notes |
|---|---|---|
| `DelayType` | `inferred`, `confirmed` | live counts: 114/138 gas, 37/41 oil (one stray `Assumed` in gas is a data error) |
| `ShelvedCancelledType` | `inferred`, `confirmed` | `inferred` for a GEM-rule dormancy change (its ref is the newest dated source on the project, never a fabricated URL); `confirmed` when a source states it. Live: 84/83 gas, 63/52 oil |
| `Fuel` (gas tab) | `gas`, `hydrogen`, `gas and hydrogen`, `coke oven gas` | Baird 2026-10-20: all lowercase, cells and dropdown (reverses the 2026-10-09 capitalized rule); never `natural gas` / `Natural Gas`. `check_shard_coverage.py` blocks anything else unless it equals the sheet's own value. **Oil/NGL tab `Fuel`** is lowercase too, except the acronyms `NGL`, `LPG` and `CO2` stay uppercase (`oil`, `NGL`, `oil, NGL`, `oil products (only)`, `condensate/NGL`, `LPG`, `CO2`). **`Status` spells it `idled`** (2026-10-20, both tabs, cells and dropdown); source maps may still say `idle`, and `normalize.normalize_status` turns it into `idled` |
| `Fuel` (oil/NGL tab) | `oil`, `NGL`, `LPG`, `oil products (only)`, `naphtha (only)`, `condensate`, `CO2`, `petrochemicals - ethylene`, `petrochemicals - propylene`, `petrochemicals - butadiene`, `petrochemicals - butylenes`, `petrochemicals - pyrolysis gasoline`, and the listed pairs such as `oil, NGL` and `NGL, oil products` | a petrochemical line always names its product, never bare `petrochemicals` (Baird 2026-12-25); ordinary ethane, propane, and butane lines stay `NGL` or `LPG` |
| `Grade` (oil/NGL tab, added 2026-12-25) | `polymer grade`, `chemical grade`, `refinery grade`, `crude` | propylene purity (at least 99.5%, about 92-96%, about 70%), and `crude` for crude butadiene; blank when no source states it, with `Grade [ref]` when one does |
| `PreviousFuel` (both tabs, added 2026-12-27) | any `Fuel` value of either tab | what a converted pipeline carried before; blank when it was never converted, and a blank is never an owed fill. Several conversions are a `; ` list, oldest first: `oil; NGL` |
| `ConversionYear` (both tabs, added 2026-12-27) | a year | the year the line started service with the new product, never the year the old service stopped or the project was announced. Blank when no source dates it; in a list, `unknown` holds the place of an undated conversion: `unknown; 2018`. Both columns are sourced in `Conversion [ref]`. Checked by `check_shard_coverage.py` and `check_discovery_staged.py` |
| `FIDStatus` | `Pre-FID`, `FID` | only populated when `Status = proposed`; genuinely capitalized like this |
| `Delayed` | `yes` | leave **blank** if not delayed — do **not** enter `no`. Live: 254 gas / 78 oil, all lowercase |
| `DataCenter` (gas tab) | `yes` | Baird 2026-10-16: leave **blank** otherwise, never `no`. `yes` with a validated `DataCenter [ref]` that names this pipeline and mentions data centers at all as a demand driver or reason for the project (ruling loosened later on 2026-10-16: one of several drivers counts, and so does a shipper whose demand for this project the source ties to data centers; 2026-10-18: so does a tie through a power plant the pipeline supplies, when the plant's filings, developer, or utility tie that plant to data center load, tagged on the expansion or lateral serving the plant; 2026-10-19: a new data center row needs only a sourced pipeline project tied to a data center or its power supply, with no endpoints or state required, the state filled when it can be inferred and the inference noted). Data center talk that is company-wide and not about this project, comes only from opponents, or concerns another row stays blank with a note. A blank is never an owed fill. Checked by `check_shard_coverage.py` and `check_discovery_staged.py` |
| `DataCenterNotes` (gas tab) | free text | Baird 2026-10-16: plain notes on the related data center (campus name and code name, developer and tenant, location, size, the power plant between the pipeline and the campus, the gas deal, status and timing), naming the source of each fact. Only beside `DataCenter = yes`, blank otherwise. Not a `[ref]` column; the refs stay in `DataCenter [ref]`. Checked by `check_shard_coverage.py` and `check_discovery_staged.py` |
| `AssociatedWithLNGExportOrImport` (gas tab) | `export`, `import` | Baird 2026-11-17 (first `yes`, changed to `export`/`import` the same day): leave **blank** otherwise, never `no`. `export` with a validated `AssociatedLNG [ref]` that names this pipeline or expansion and ties it to LNG export in any way: it delivers into an export terminal, carries feedgas toward one (upstream supply lines count when the source ties this project to LNG), an exporter is a named shipper, or LNG exports are among the demand drivers named for the project. Mexican terminals exporting US gas count. Tag the expansion or lateral the source names, not the legacy mainline. `import` when the tie is only to an LNG import terminal; a line tied to both is `export`. Terminals outside the US (Mexico, Canada) count. Company-wide or opponent-only LNG talk stays blank. Checked by `check_shard_coverage.py` |
| `AssociatedLNGTerminal(s)` (gas tab) | terminal names | Baird 2026-11-17: filled only when a source names the terminal, written as GEM's LNG terminal tracker writes it (`Sabine Pass LNG Terminal`), several joined by comma and space. Never `yes`, `no`, or a URL. Shares `AssociatedLNG [ref]` with the flag |
| `AssociatedLNGNotes` (gas tab) | free text | Baird 2026-11-17: plain notes on why the pipeline is tied to the terminal (delivers into it or carries feedgas toward it, the shippers or supply deal), naming the source for each fact. Blank when the flag and the terminal are both blank. Not a `[ref]` column |
| `Opposition` | `yes`, `no` | **the sheet is genuinely inconsistent here** — gas holds `no` 66 / `Yes` 46 / `yes` 29 / `No` 26, oil is uniformly lowercase. Write lowercase; do not mass-restyle existing cells without Baird's say-so |

## Length and capacity units (`LengthKnownUnits`, `CapacityUnits`)

Record the **unit the source states** (Baird 2026-10-02): `mi` for a source in miles, `km` for kilometres,
`MMcf/d`, `bcm/y`, `MMSCMD`, `mill.Sm3/day`, `Dth/d` and the other tokens already on the sheet as written. Never convert
the number to the cell's current unit; change the units cell with it. The km and bcm/y columns are computed.

## Cost units (all `*CostUnits` fields)

`ProjectLevelCostUnits` / `SegmentCostUnits` / `H2CostUnits` hold a **bare
currency code only** (`USD`, `EGP`, `EUR`, `RMB`, …) — **never a multiplier**
(`EGP million`, `USD (millions)`, `bn`). The magnitude lives in the cost number
itself: a "336 million EGP" source is staged as `ProjectLevelCost = 336000000`,
`ProjectLevelCostUnits = EGP`. The shard merges WARN on multiplier strings
(`merge_qc.bad_cost_units`) — fix the shard, don't hand-edit the merged JSON.

## Free-but-constrained fields

- `RouteType` — match the exact dropdown strings from the sheet, e.g.
  `Not mapped (but could be — route or endpoints are known)`,
  `Mapped route (at any accuracy)`, `Unavailable (cannot find route)`.
  `Not mapped` is the default for nonzero length with no route; `Unavailable` only after an exhaustive route search (Baird 2026-10-20).
  Pull a live row to confirm the current exact strings before populating.
- `RouteLocation` — REMOVED from both tabs (2026-07-30): a repo geojson is the
  source of truth; don't stage values for it.

## RouteAccuracy: the unbuilt cap (Baird 2026-08-06)

`high` and `very high (within meters)` are reserved for **pipe that is built, or
whose construction can be traced from satellite imagery**. Any row whose `Status`
is `proposed`, `shelved`, `cancelled`, or `construction` caps at **`medium`**, no
matter how cleanly the route was traced or how authoritative the shapefile was. A
planned or in-progress alignment is not an as-built, so tracing quality can't raise
it above `medium`.

- **In scope of the cap:** `proposed`, `shelved`, `cancelled`, `construction` — all
  four are a mechanical sweep, no per-row judgment.
- **Not in scope:** `operating`, `mothballed`, `idled` (built pipe), and `retired`
  (was built — a traced route stays legitimate).
- **Not in scope:** network-level rows with a blank or `mixed status` `Status`
  (they aggregate operating segments).
- The cap only moves `RouteAccuracy`. It never touches `RouteType` — a downgraded
  row keeps `Mapped route (at any accuracy)`, so the three-way sync rule
  (`docs/sops/route_creation.md`) is unaffected.
- Applied tracker-wide 2026-08-06 in two passes: 268 cells for
  proposed/shelved/cancelled (51 oil, 217 gas) plus 90 cells for `construction`
  (16 oil, 74 gas) = **358 cells**. Backups
  `notes/routeaccuracy-downgrade-20260806-backup.csv` and
  `…-20260806-construction-backup.csv`. The rule is also documented upstream in the
  GOIT/GGIT pipelines manual (RouteAccuracy bullet) and in all three
  `Data dictionary - *` tabs of the backend sheet.
- **Hydrogen is untouched**: the `Hydrogen pipelines` tab had 143 rows matching the
  same pattern as of 2026-08-06 — out of this project's scope, not swept.

## Status-logic conventions (from the research workflow)

- No development updates **2 years** post-proposal → `shelved`.
- No development updates **4+ years** post-proposal → `cancelled`.
- **Age-check every `proposed` row and every `proposed` value you keep or offer (Baird 2026-10-16, P4449).** A `proposed` status whose newest dated evidence (or proposal/start year) is more than 2 years old is checked for `shelved` + `ShelvedCancelledType = inferred`; more than 4 years, for `cancelled` + `inferred`. This applies to a `confirm` verdict and to a rival candidate that keeps `proposed`, not only to rows the sweep already flags: a stale start year (2022) beside a `proposed` status is the trigger. If a newer source shows the project alive or built, that source wins and the age rule does not fire.
- Confirmed cancelled by owner/news → `cancelled` + `ShelvedCancelledType = confirmed`.
- Inferred by the GEM dormancy rule → `ShelvedCancelledType = inferred`, ref = the newest dated independent source on the project (the last evidence it was alive), AND the matching `ShelvedYear` / `CancelledYear` = the year of that source PLUS the quiet period, +2 shelved and +4 cancelled (Baird 2026-10-20, P3972: last news 2023 means ShelvedYear 2025; never an inferred status without its year, and not inferred at all while that year is still in the future).
- Date consistency: `Status = operating` ⇒ a `StartYear1` should exist;
  `Status = cancelled` ⇒ a `CancelledYear` (or `StopYear = presumed` for the 4-year rule).

See `docs/reference/confidence_tiers.md` for the green/yellow/red confidence rubric
and `docs/reference/gem_schema.md` for the column-level schema.
