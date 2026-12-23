SCOPE: UNITED STATES oil (GOIT tab), slice GC2: Louisiana, offshore Gulf of Mexico and Texas-to-Louisiana CRUDE lines (Shell, Enbridge, Genesis, Enterprise, ExxonMobil, LOOP, Capline, Zydeco, PELA, Caddo, Blue Marlin). 36 rows, 32 operating, 3 under construction (P7987 Canyon, P7988 Rome, P7989 Oceanus) and 1 proposed (P3156 Blue Marlin Offshore Port). **LEAN PASS** (your contract's LEAN PASS section binds). Status review is on for every row. The LIQUIDS ADDENDUM at the end of your contract binds too: read it first.

WHY THIS BATCH EXISTS. A national-lab energy-systems model needs state-to-state crude capacity. What matters, in order: Capacity (with unit and the right scope), StartState/Province and EndState/Province, Diameter, Pressure, status of in-development lines and expansions, then routes. Background: `docs/liquids/README.md` ("Pilot results" section only).

WHAT IS OWED.
- Every `MISSING_REF` unit (rule 4e): the value is on the sheet, so find the document that states it and stage `REFS_ADDED` with the SAME value, or a sourced change when the sources clearly disagree, or `UNRESOLVED` saying what you searched.
- `MISSING_VALUE` units for **Capacity, Diameter and Length** are owed in this batch (the model needs them). A blank **StartState/Province or EndState/Province** is owed too: stage it with that row's `StartLocation [ref]` or `EndLocation [ref]` unit when a source names the terminus. Other blanks are deferred: stage one only if a page you already opened states it.
- One status record and one validity record per row.

OFFSHORE STATE CONVENTION (many rows here start offshore).
- A line that starts in federal waters of the Gulf has no US state at that end. Several sheet rows already write `Gulf of Mexico` in StartState/Province for that case (P7987, P7988, P0106, P0107). Use that same value for a blank offshore start ONLY when a source names the offshore origin (platform, field, block or hub such as Ship Shoal 332, Green Canyon, Mississippi Canyon). Put the platform or block in the note.
- Never invent a coastal state for an offshore end, and never turn `Gulf of Mexico` into `Louisiana` because the line lands there: start and end are the two termini.
- Landfall and onshore end state (Louisiana or Texas) need a source that names the onshore terminal or station.

CAPACITY TRAPS (read before staging any capacity).
- **Expansion rows carry the INCREMENT, not the new total** (P3694 Amberjack Debottleneck, P5477 Ship Shoal Expansion, P2546/P2587/P7394 Zydeco expansions, P2580 PELA Reversal and Expansion, P3832 Capline Reversal). A source giving the new system total is not a ref for the increment unless it states the increment.
- **System totals are not segment capacities.** Shell Midstream and Genesis filings often give one figure for a system (Mars, Amberjack, Zydeco, CHOPS). Match the figure to the segment the row describes; a system-only figure is partial (low or medium, say so).
- **Nameplate vs current vs after expansion.** Stage the figure the source states, in its own unit (bpd, b/d, Mb/d, MBbl/d), and name which one it is.
- **Expansion with no new pipe** (pump stations, reversal, debottleneck): `LengthKnown = 0` and Diameter blank, per the hard requirement. Do not stage the mainline's diameter onto it.
- Diameter cells can hold several values ("20, 24"). A source supporting one part means look for the others, never rewrite the cell to one value.

SOURCE LADDER (try in this order).
1. **SEC filings.** EDGAR full-text search: `https://efts.sec.gov/LATEST/search-index?q=%22Amberjack%22&forms=10-K` (swap the phrase; also 10-Q, 8-K, S-1). Read with `python scripts/fetch.py <url> --text`. Most useful here: Shell Midstream Partners 10-Ks 2014 to 2021 and its 2014 S-1 (per-pipeline tables for Zydeco, Mars, Amberjack, Auger, Delta, Endymion, Odyssey, Proteus, Na Kika, LOCAP, Poseidon, Lockport), Genesis Energy 10-Ks (CHOPS, Poseidon, SEKCO, Shenzi, Eugene Island), Enterprise Products 10-Ks (Constitution and other offshore lines), Plains All American and MPLX 10-Ks (Capline), Energy Transfer 10-Ks (PELA, Bayou Bridge context), Enbridge annual reports and 40-F filings (Canyon, Stampede, Big Foot, Heidelberg, Vito). The newest fiscal year wins; an older one may sit beside it.
2. **Federal offshore pipeline records.** The Bureau of Safety and Environmental Enforcement (BSEE) pipeline data and the Bureau of Ocean Energy Management (BOEM) environmental assessments for new lines give segment diameter, product, length and origin and destination platforms. Find the page through a search; cite only a page that loads and names this line.
3. **Operator pages and press releases**, live or Wayback: shell.us, enbridge.com, genesisenergy.com, loopllc.com, plains.com, energytransfer.com, exxonmobil.com. FID and in-service releases state capacity and diameter for Canyon, Rome and Oceanus.
4. **FERC** orders and tariffs for interstate lines (Capline, Zydeco, Caddo, PELA). Find them through eLibrary or a search; guessed FERC URLs 404. Form 6 page 700 barrels are throughput, never capacity.
5. **Louisiana Department of Energy and Natural Resources** (formerly DNR) records and the Louisiana Public Service Commission, for intrastate lines.
6. **Trade press**: Oil & Gas Journal, Offshore magazine, Reuters, Argus, Hart Energy, Oil and Gas Watch (read through `url_verifier`). Often walled; try Wayback.
7. EIA petroleum tables and PHMSA data are context for plausibility, never a per-pipeline ref.

ROW-SPECIFIC TRAPS.
- **Possible duplicate across batches:** P3156 Blue Marlin Offshore Port (BMOP) Oil Pipeline (proposed, Louisiana to Texas) and P7348 Blue Marlin Offshore Port / Stingray conversion (swept in GC1). Run the duplicate test in your validity record and name P7348; never stage a deletion. Status: check the newest MARAD/Coast Guard license docket and Energy Transfer statements, and apply the dormancy rule (rule 2) if it has gone quiet.
- **P7987 Canyon, P7988 Rome, P7989 Oceanus** reached FID in 2024 for deepwater fields. Check whether any is now in service; a move to operating needs two publishers for green, and update StartYear with it.
- **P2655 Stampede** reads Texas to Gulf of Mexico, and **P7394 Zydeco Houma-Caillou Island Expansion** reads Texas to Louisiana although Houma and Caillou Island are both in Louisiana. Check both start states against a source; stage the correction if one names the termini.
- **P0048 Caesar** has EndState `Texas, Louisiana`. Check what the line's two termini are; a multi-value end state is fine only if the line truly splits.
- **P0365 Big Foot** lists `Texas Eastern Transmission LP` as owner, which is a gas pipeline company. Check the owner; Big Foot crude line is an Enbridge asset in filings.
- **Shell Midstream Partners LP** was taken private by Shell in 2022 and no longer files. It may still be the right lowest-level holder only if no pipeline company LLC (Zydeco Pipeline Company LLC, Mars Oil Pipeline Company LLC, Amberjack Pipeline Company LLC and so on) is named. Stage the lowest-level holder a source names.
- **P0051 Capline** and **P3832 Capline Reversal**: the reversal (Patoka to St. James, in service 2022) moved no new pipe. Check its capacity figure is the reversal's, and check the mainline row's status, since the old southbound service stopped.
- **P0104 / P2580 PELA** and **P0089 / P2587 / P2546 / P7394 Zydeco**: mainline plus expansions. Run the duplicate test between mainline and expansion only if their values match exactly.
- **P3861 LOOP Main Oil Line** and **P3862 LOCAP**: LOOP's own site states capacities and diameters; check the scope (port vs pipeline).
- Rows with blank states and no Louisiana tie (P0055 Constitution, P0120 Proteus, P0030 SEKCO, P0127 Shenzi) are deepwater lines: start and end are platforms or offshore hubs, so the offshore state convention above applies at both ends when the source names them.

OWNERS. Owner<N> is the lowest-level holder (the JV or pipeline company LLC), never a parent. Ignore every Parent column. Use `entity_lookup.py` and `entity_style.py` before staging an owner or operator.

INDEPENDENCE. One origin: an operator page plus the same operator's 10-K plus a wire story of its press release. Two origins: operator or 10-K plus a BSEE or BOEM record, a FERC filing, a state record, or trade press with its own reporting. A status change needs two publishers to be green.

GEM.WIKI. Open every harvested wiki citation your row has first, as your contract says (never cite the wiki itself). If the batch has no harvested pool, go straight to the ladder above.

NOTES STYLE. Notes are for a person: short plain sentences, one idea each. Name the source by what it is ("Shell Midstream Partners' 2020 annual report"). Say what was not found, in words. No em-dashes, arrows or repo jargon.
