SCOPE: UNITED STATES oil (GOIT tab), slice MW: Midwest, Northern Plains and East crude lines (Enbridge Mainline and its US extensions, Bakken lines in North Dakota and Montana, Illinois and Ohio lines, Portland-Montreal and Laurel in the east). 53 rows: 51 operating, 1 under construction (P5106 Line 5 Bad River relocation), 1 proposed (P2584 Line 5 Straits tunnel replacement). **LEAN PASS** (your contract's LEAN PASS section binds). Status review is on for every row. The LIQUIDS ADDENDUM at the end of your contract binds too: read it first.

WHY THIS BATCH EXISTS. A national-lab energy-systems model needs state-to-state crude capacity. What matters, in order: Capacity (with unit and the right scope), StartState/Province and EndState/Province, Diameter, Pressure, status of in-development lines and expansions, then routes. Background: `docs/liquids/README.md` ("Pilot results" section only).

WHAT IS OWED.
- Every `MISSING_REF` unit (rule 4e): the value is on the sheet, so find the document that states it and stage `REFS_ADDED` with the SAME value, or a sourced change when the sources clearly disagree, or `UNRESOLVED` saying what you searched.
- `MISSING_VALUE` units for **Capacity, Diameter and Length** are owed in this batch. A blank **StartState/Province or EndState/Province** is owed too: stage it with that row's `StartLocation [ref]` or `EndLocation [ref]` unit when a source names the terminus. Other blanks are deferred: stage one only if a page you already opened states it.
- One status record and one validity record per row.

CROSS-BORDER ROWS (Canada and United States). Rows whose CountriesOrAreas lists Canada keep km for length when the sheet holds km: the miles-back-to-km rule does not apply to shared pipelines. Capacity for a cross-border line is the line's figure, not the US share. Canada Energy Regulator (CER) documents are good sources for the Canadian side (Line 1, 2, 3, 4, 65, 67 Alberta Clipper, Express, Keystone, Cochin, Southern Lights); never cite them for a US-only segment unless they name it.

CAPACITY TRAPS (read before staging any capacity).
- **Expansion rows carry the INCREMENT, not the new total** (P2094 Alberta Clipper Expansion, P2590 and P2592 Alberta Clipper pump upgrades, P2620 / P3180 / P3181 / P3182 Southern Access expansions 1 to 4, P2671 Express Expansion, P3179 Dakota Access Expansion, P2583 Platte Expansion, P1996 Woodpat, P2668 Patoka-to-Lima, P5482 Ozark capacity expansion, P3825 Laurel flow reversal). A source giving the new system total is not a ref for the increment unless it states the increment.
- **Enbridge Mainline line numbers.** Line 67 is Alberta Clipper; Line 61 is Southern Access; Line 78 replaced Line 6B's Illinois and Indiana leg; Line 6 in the sheet (P0015, Superior to Ontario) is today Lines 5 and 6 split: check which line the row's figures describe. Line 14/64 is one pipe. Annual capacity figures in Enbridge's annual report and its "Mainline system" pages are per line; cite the line, not the system.
- **Expansion with no new pipe** (pump stations, drag reducer): `LengthKnown = 0` and Diameter blank, per the hard requirement. P2094 Alberta Clipper Expansion carries 3.00 length and 36 inches: check whether any new pipe was laid. P2513 and P5483 carry 406 miles for a Patoka-to-Catlettsburg expansion: check whether new pipe was laid.
- Diameter cells can hold several values ("18, 20"). A source supporting one part means look for the others, never rewrite the cell to one value.

DIRECTION AND STATE CHECKS.
- **P0005 Cochin** was reversed in 2014 and now carries condensate (diluent) from Kankakee County, Illinois, to Fort Saskatchewan, Alberta. The sheet says Windsor, Ontario, as the start. Check both ends and say in the validity record whether condensate service makes it a classification question (Fuel). Same test for **P0133 Southern Lights** (diluent, Manhattan, Illinois to Edmonton).
- **P2583 Platte Expansion** reads Illinois to Wyoming. Platte flows from Casper, Wyoming, to Wood River, Illinois. Check the direction and the ends.
- **P0063 Double H**: StartLocation says "Bakken Shale, Wyoming" with state North Dakota. Find the actual start (Dore, North Dakota, per older reports) and the end (Guernsey, Wyoming).
- **P2513** has the state typo "Kentuky" and **P3825** has "Pittburgh". A typo fix is a staged change with the ref that names the place.
- **P0118 Portland-Montreal**: crude flows have been near zero since about 2016 and the line has been reported idle. Check the newest status; the sheet vocabulary has `idled` and `mothballed`; stage one only when sources say flows stopped (idled) or the line was taken out of service and preserved (mothballed). Check the 600,000 figure against the line's own description (it was several lines with different capacities).
- Rows with no StartLocation (P0067, P0069, P2513, P2520, P2554, P2571, P2583, P2590, P2592, P2608, P2620, P2638, P2668, P3179, P3182, P5106, P5185, P5199, P5200, P5482, P5483, P2094): fill the terminal or town from a source.

DUPLICATE TESTS (validity record; never stage a deletion).
- **P2513 vs P5483**: both are a "Patoka-to-Catlettsburg Expansion" at 14,000 and 406 miles; P2513 is under the Capline name, P5483 under Ozark. Decide which pipeline the project belongs to (Marathon's Ozark-Woodpat-Capline chain), and flag the other as a likely duplicate.
- **P0069 Line 61 vs P2618 Southern Access Extension vs P0031 Southern Access Extension**: P0031 is the same project as P2618 but listed from Edmonton, Alberta, with a 270 length. Check.
- **P0067 Line 14/64 vs P0069 Line 61** (both Wisconsin to Illinois, different pipes).
- **P0024 Keystone Mainline** vs the GC4 Keystone phase rows (P5136, P5156): check the scope does not overlap.
- **P2584 Line 5 Replacement (tunnel) vs P5106 Bad River relocation**: separate projects; check each status and figures.

SOURCE LADDER (try in this order).
1. **SEC filings and Canadian filings.** EDGAR full-text search: `https://efts.sec.gov/LATEST/search-index?q=%22Alberta%20Clipper%22&forms=10-K` (swap the phrase; also 40-F, 10-Q, 8-K). Read with `python scripts/fetch.py <url> --text`. Most useful here: Enbridge (40-F and annual report; Enbridge Energy Partners 10-Ks up to 2018 give line-by-line capacity and diameter), Energy Transfer (Dakota Access, Bakken Pipeline), MPLX and Marathon (Ozark, Woodpat, Cornerstone, Patoka-to-Lima), Plains All American (Capline, Cactus not here), Tallgrass (Double H), Hess Midstream, Kinder Morgan (Cochin), South Bow (Keystone). The newest fiscal year wins.
2. **Regulators**: Canada Energy Regulator for cross-border lines; FERC orders and tariffs; Minnesota PUC (Line 3, Minnesota Pipeline), Michigan PSC and EGLE (Line 5 tunnel, Line 6B / 78), Wisconsin DNR (Bad River relocation), North Dakota PSC siting orders (good for diameter and length of Bakken lines), Illinois Commerce Commission, US Army Corps (Line 5 tunnel permit).
3. **Operator pages and press releases**, live or Wayback.
4. **Trade press**: Oil & Gas Journal, Reuters, Argus, RBN Energy, Pipeline & Gas Journal, Bismarck Tribune and other local papers for North Dakota lines, Oil and Gas Watch (read through `url_verifier`).
5. EIA petroleum tables and PHMSA data are context for plausibility, never a per-pipeline ref.

OWNERS. Owner<N> is the lowest-level holder (the JV or operating company that holds the line), never a parent. Ignore every Parent column. Use `entity_lookup.py` and `entity_style.py` before staging an owner or operator. Changes to check: Enbridge Energy Partners rolled into Enbridge in 2018 (the US carrier is often Enbridge Energy LP); Keystone from TC Energy to South Bow (2024); Dakota Access and Energy Transfer Crude Oil Company shares (Energy Transfer, MPLX, Enbridge and Phillips 66 holdings).

INDEPENDENCE. One origin: an operator page plus the same operator's annual filing plus a wire story of its press release. Two origins: operator or filing plus a regulator record, or trade press with its own reporting. A status change needs two publishers to be green.

GEM.WIKI. Open every harvested wiki citation your row has first, as your contract says (never cite the wiki itself). If the batch has no harvested pool, go straight to the ladder above.

NOTES STYLE. Notes are for a person: short plain sentences, one idea each. Name the source by what it is ("Enbridge's 2025 annual report"). Say what was not found, in words. No em-dashes, arrows or repo jargon.
