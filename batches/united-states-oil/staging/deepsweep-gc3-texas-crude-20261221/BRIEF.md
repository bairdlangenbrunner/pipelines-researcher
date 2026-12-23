SCOPE: UNITED STATES oil (GOIT tab), slice GC3: Texas crude lines not covered by GC1 (Permian gathering and long-haul, Eagle Ford and South Texas, Houston and Beaumont links, Gulf deepwater export ports, two offshore lines landing in Texas). 64 rows: 56 operating, 1 under construction (P7990 Gray Oak pump expansion), 8 proposed (the SPOT, Texas GulfLink and Bluewater Texas port pipelines). **LEAN PASS** (your contract's LEAN PASS section binds). Status review is on for every row. The LIQUIDS ADDENDUM at the end of your contract binds too: read it first.

WHY THIS BATCH EXISTS. A national-lab energy-systems model needs state-to-state crude capacity. What matters, in order: Capacity (with unit and the right scope), StartState/Province and EndState/Province, Diameter, Pressure, status of in-development lines and expansions, then routes. Background: `docs/liquids/README.md` ("Pilot results" section only).

WHAT IS OWED.
- Every `MISSING_REF` unit (rule 4e): the value is on the sheet, so find the document that states it and stage `REFS_ADDED` with the SAME value, or a sourced change when the sources clearly disagree, or `UNRESOLVED` saying what you searched.
- `MISSING_VALUE` units for **Capacity, Diameter and Length** are owed in this batch. A blank **StartState/Province or EndState/Province** is owed too: stage it with that row's `StartLocation [ref]` or `EndLocation [ref]` unit when a source names the terminus. Other blanks are deferred: stage one only if a page you already opened states it.
- One status record and one validity record per row.

CAPACITY TRAPS (read before staging any capacity).
- **Expansion rows carry the INCREMENT, not the new total** (P1993 and P2506 BridgeTex expansions, P3728 Seaway Expansion 1, P5478 and P5479 NuStar capacity expansions, P5481 Koch expansion, P7990 Gray Oak pump expansion, P3727 Double Eagle KMCC Expansion). A source giving the new system total is not a ref for the increment unless it states the increment.
- **System totals are not segment capacities.** Plains, Enterprise, Energy Transfer and Kinder Morgan 10-Ks often give one figure for a whole system. Match the figure to the segment the row describes; a system-only figure is partial (low or medium, say so).
- **Nameplate vs current vs after expansion.** Stage the figure the source states, in its own unit, and name which one it is.
- **Expansion with no new pipe** (pump stations, drag reducer, reversal): `LengthKnown = 0` and Diameter blank, per the hard requirement.
- Diameter cells can hold several values ("12, 14, 16"). A source supporting one part means look for the others, never rewrite the cell to one value.

STATE ENDPOINTS: KNOWN SHEET ERRORS TO FIX FROM A SOURCE.
- **P3164, P3857, P3858 (SPOT pipelines)**: StartState/Province holds a gem.wiki URL, not a state. Stage `Texas` (with the start place, such as ECHO Terminal or Oyster Creek, in StartLocation if blank) from a source that names the terminus, and say in the note that the cell held a link.
- **P0082 Galveston Block A244 / BANJO**: EndState/Province reads `Texs`. Stage `Texas` from a source that names the onshore end. Its start is offshore: use the offshore convention below.
- **P2585 Pony Express Platteville Expansion** reads Hereford, Texas to Platteville, Texas. Hereford and Platteville are in Colorado (Weld County); Pony Express runs from Wyoming and Colorado to Cushing, Oklahoma. Check and stage the correct states.
- **P3834 Plantation Pipeline Roanoke Expansion** reads Texas to Texas with `Fuel = oil`. Plantation Pipeline is a refined-products line in the Southeast (Louisiana to Virginia). Run the classification test in your validity record: name the right states and fuel from a source. Stage state corrections; flag the fuel as a classification concern rather than changing Fuel yourself.
- **Offshore convention.** A line that starts in federal Gulf waters has no US state at that end. Rows on this sheet write `Gulf of Mexico` for it. Use that for P0050 CHOPS, P0082 and P2543 Heidelberg only when a source names the offshore origin (platform, block or hub); put the platform or block in the note. Never turn an offshore end into a coastal state.
- Blank-state rows (P2543, P2550, P3727, P3728, P3729, P4477, P5187, P6528, P6548, P2042 end): fill from a source that names the termini.

SOURCE LADDER (try in this order).
1. **SEC filings.** EDGAR full-text search: `https://efts.sec.gov/LATEST/search-index?q=%22Gray%20Oak%22&forms=10-K` (swap the phrase; also 10-Q, 8-K, S-1). Read with `python scripts/fetch.py <url> --text`. Most useful here: Plains All American (Cactus, Sunrise, Basin context), Enterprise Products (South Texas, Seaway, Midland-to-ECHO context, SPOT), Energy Transfer and Sunoco LP (NuStar South Texas lines after Sunoco bought NuStar in 2024), Kinder Morgan (KMCC, Double Eagle, Wink), Magellan and ONEOK (BridgeTex, Longhorn, Seahawk and Double Eagle after ONEOK bought Magellan in 2023), Phillips 66 (Gray Oak), EPIC Crude (S-1 and Plains filings), MPLX (Wink to Webster), TC Energy 40-F and annual reports (Keystone HoustonLink and Port Neches Link), Enbridge (Ingleside, Seaway, Gray Oak share, Heidelberg). The newest fiscal year wins; an older one may sit beside it.
2. **Texas Railroad Commission pipeline layer** (layer 13 = crude, products, NGL; no auth). It gives operator, system, subsystem, DIAMETER, T-4 permit and permit miles, never capacity or pressure. Query and cite the query URL (the bare layer URL fails the verifier):
   `https://gis.rrc.texas.gov/server/rest/services/rrc_public/RRC_Public_Viewer_Srvs/MapServer/13/query?where=SYSTEM_NAME+LIKE+%27%25GRAY%20OAK%25%27&outFields=OPERATOR,SYSTEM_NAME,SUBSYSTEM_NAME,DIAMETER,T4PERMIT,T4PERMIT_MILES,COMMODITY_DESCRIPTION&returnGeometry=false&returnDistinctValues=true&f=json`
   (verified 2026-12-18: Cactus = 20 in, permit 10591; Cactus II = 26 in, permit 10590). The layer names the system the operator registered, which may differ from the GEM name; tie a feature to the row by operator plus subsystem endpoints. A Texas diameter from this layer is a validated ref when the system and endpoints match.
3. **Deepwater port dockets** (SPOT, Texas GulfLink, Bluewater Texas): the Maritime Administration and Coast Guard license dockets on regulations.gov (MARAD-2019-0011 style numbers), the Federal Register notices, and the final environmental impact statements give pipeline length, diameter and capacity per segment. Find the docket through a search.
4. **Operator pages and press releases**, live or Wayback. Open-season and in-service releases state the increment for expansions.
5. **FERC** orders and tariffs for interstate lines (Seaway, Keystone, Pony Express). Find them through eLibrary or a search; guessed FERC URLs 404. Form 6 page 700 barrels are throughput, never capacity.
6. **Trade press**: Oil & Gas Journal, Reuters, Argus, Hart Energy, RBN Energy, Pipeline & Gas Journal (often walled; try Wayback), Oil and Gas Watch (read through `url_verifier`).
7. EIA petroleum tables and PHMSA data are context for plausibility, never a per-pipeline ref.

STATUS TRAPS.
- **Deepwater export ports** (P3164, P3857, P3858 SPOT; P3166, P3859, P3860 Texas GulfLink; P3863, P3864, P3865 Bluewater Texas): SPOT got its Maritime Administration license in 2024; check the newest licensing, FID and construction news for each port. Apply the dormancy rule (rule 2) to a port that has gone quiet. P7348 Blue Marlin (GC1) and P3156 (GC2) are the fourth port; do not duplicate their findings.
- **P7990 Gray Oak expansion** (construction): check whether the added pump stations are in service.
- **P2012 Wolfcamp Connector / Medallion Midland Basin**: updated 2026-12-20 (set operating, 47 mi, 16 in). Do not re-propose those values; refs only.

DUPLICATE AND CLASSIFICATION TESTS (validity record; never stage a deletion).
- **P3159 Keystone Port Neches Link Oil Pipeline** and **P6528 Keystone Port Neches Link**: likely the same line on two rows.
- **P3727 Double Eagle KMCC Expansion** vs **P0094 KMCC** and **P0062 Double Eagle**.
- **P0399 / P2042 Oryx Phase I / II**, **P0045 / P0046 / P2623 / P0073 Cactus, Cactus II, Taft Connector, "Cactus III (EPIC)"**: check the P0073 name; the EPIC Crude line is not called Cactus III by its owner. Stage the owner's name to OtherEnglishNames only if a source uses it.
- **P0130 / P5481 South Texas Crude Oil (Koch)**, **P2527 Enterprise South Texas Eagle Ford Expansion**, **P2656 / P2657 / P5478 / P5479 / P5480 NuStar South Texas**, **P6501 ODEM**: several operators use "South Texas crude system"; tie each row to its operator.
- **P0095 Longhorn crude system**: Longhorn also exists as a products line on this tab (P7274); this row is the crude conversion.

OWNERS. Owner<N> is the lowest-level holder (the JV or operating company that holds the line), never a parent. Ignore every Parent column. Use `entity_lookup.py` and `entity_style.py` before staging an owner or operator. Sales since 2023 to check: Magellan to ONEOK (2023), NuStar to Sunoco LP (2024), EPIC Crude to Plains (2025), Medallion to ONEOK (2024).

INDEPENDENCE. One origin: an operator page plus the same operator's 10-K plus a wire story of its press release. Two origins: operator or 10-K plus the Railroad Commission layer, a FERC filing, a port license docket, or trade press with its own reporting. A status change needs two publishers to be green.

GEM.WIKI. Open every harvested wiki citation your row has first, as your contract says (never cite the wiki itself). If the batch has no harvested pool, go straight to the ladder above.

NOTES STYLE. Notes are for a person: short plain sentences, one idea each. Name the source by what it is ("Plains All American's 2025 annual report"). Say what was not found, in words. No em-dashes, arrows or repo jargon.
