SCOPE: UNITED STATES oil (GOIT tab), refined products slice. 26 rows: gasoline, diesel and jet fuel lines, plus mixed rows that also carry NGL or naphtha, one condensate line (P2647) and one naphtha line (P7272). 20 operating, 2 under construction (P7276, P7993), 3 proposed (P7359, P7271, P7272); check each. **LEAN PASS** (your contract's LEAN PASS section binds). Status review is on for every row. The LIQUIDS ADDENDUM at the end of your contract binds too: read it first. P2647 and P7272 are existing rows and stay in this batch although the addendum leaves naphtha-only lines out of the update.

WHY THIS BATCH EXISTS. A national-lab energy-systems model needs state-to-state refined products capacity. What matters, in order: Capacity (with unit and the right scope), StartState/Province and EndState/Province, Diameter, Pressure, status of in-development lines and expansions, then routes.

WHAT IS OWED.
- Every `MISSING_REF` unit (rule 4e): find the document that states the value and stage `REFS_ADDED` with the SAME value, or a sourced change when the sources clearly disagree, or `UNRESOLVED` saying what you searched.
- `MISSING_VALUE` units for **Capacity, Diameter, Length and the start and end locations**. A blank **StartState/Province or EndState/Province** is owed too, staged with that row's `StartLocation [ref]` or `EndLocation [ref]` unit when a source names the terminus. Other blanks are deferred: stage one only if a page you already opened states it.
- One status record and one validity record per row.

NO WIKI STEP IN THIS BATCH. Do NOT open gem.wiki at all, by any route: its zone is closed to our scripts until its administrator says otherwise. There is no harvested citation pool. Ignore the contract's instructions to read the wiki page or `wiki_citations.json`, and go straight to the source ladder below.

UNITS. Stage length and capacity in the unit the source states. If the sheet holds a km conversion of a miles figure and a validated ref states miles, stage the change back to miles (P0108 Olympic and P0136 UNEV read in km; check them).

CAPACITY TRAPS.
- **Expansion rows carry the INCREMENT, not the system total** (P7359, P7271, P7275).
- **Capacity differs by leg.** SFPP, Explorer, Plantation, North System and TEPPCO telescope. Say which leg a figure belongs to. A system total or a throughput ("transported 340,000 bpd in 2025") is not a capacity: never stage it as one.
- Barrels per day of gasoline equivalent, or a figure that depends on the product mix, is stated as such in the note.

ROW BY ROW.
- **SFPP (P7358 East, P7362 West, P7273 North, P7360 San Diego, P7361 Oregon, P7359 East Line expansion).** Kinder Morgan's 10-K property pages give miles, diameters and markets per line; FERC and California PUC tariff cases give capacities. The owner on the sheet is Kinder Morgan Inc; the lowest-level holder should be SFPP, L.P.: check and stage the change with a ref. East Line ends: El Paso, Texas to Tucson and Phoenix. P7359: find out whether the 10,000 bpd expansion was built, replaced or dropped; Western Gateway may have superseded it. A proposal last heard of more than two years ago meets the shelved test, more than four the cancelled test (year = newest dated source plus 2 or 4).
- **P7993 Western Gateway** (Phillips 66 and Kinder Morgan). The sheet says under construction: verify against the newest news whether a final investment decision was announced and whether construction has started. An open season alone is `proposed`. Check end points, length, diameter and capacity in the newest release, and the owner (joint venture company if one is named).
- **P7272 Diamondback** (Brownsville to Matamoros, two pipes): check whether it was ever built. A Mexican end makes this a cross-border row.
- **P7367 ONEOK Refined Products System** (formerly Magellan). About 9,800 miles in many states: it is a network, not one line. Give the start and end states only if a source describes them. Do not force a single capacity onto it. Say in the validity record which named legs would make better rows.
- **P7276 ONEOK Denver expansion**: check progress, start date, diameter and capacity (35,000 bpd first stage, and what the later stage is).
- **P7274 and P7275 (Longhorn refined products system and expansion)**: Magellan's West Texas products line, Odessa and Crane to El Paso, is a separate service from the Longhorn crude line, which runs the other way. Check that both rows are products, that the 270 miles and 70,000 bpd belong to this line, and whether P7275 is a new parallel pipe or a loop of P7274.
- **P7270 and P7271 Seminoe** (Billings, Montana to Sheridan, Casper and Sinclair, Wyoming; Phillips 66): fill the blank ends; check the expansion's status with the dormancy test.
- **P0136 UNEV** (Woods Cross, Utah to Cedar City and Las Vegas): HF Sinclair's 10-K for fiscal 2025 has the current figures and ownership: https://www.sec.gov/Archives/edgar/data/1915657/000191565726000016/dino-20251231.htm
- **P0006 Explorer** (Gulf Coast to Tulsa, St. Louis and the Chicago area): the row lists shareholders as owners. The lowest-level holder is Explorer Pipeline Company: check. 660,000 bpd is one leg's figure; check which.
- **P0115 Plantation** (Louisiana to the Washington, D.C. area): Kinder Morgan and ExxonMobil own Plantation Pipe Line Company. 700,000 bpd and 3,100 miles: check both.
- **P2739 Laurel** (Pennsylvania): reversal and bidirectional rows exist separately (P3825, P8389). Philadelphia area to Pittsburgh; check whether the flow direction on this row is still right.
- **P0108 Olympic** (Washington to Portland, Oregon): BP and Enbridge. Check whether an ownership sale has been reported since 2024. Start Blaine is suspect: the line serves the Cherry Point, Ferndale and Anacortes refineries. Note the November 2025 leak outage, but an outage is not a status change if service resumed.
- **P6489 TEPPCO** (Enterprise; Texas Gulf Coast to the Midwest and Northeast): both the ends and the owner are blank and the sheet says Texas to Texas for 3,423 miles. Enterprise's newest 10-K property table is the source. Parts were repurposed for ethane (ATEX, P-numbers exist) and for Texas Western: subtract nothing yourself, say what the source counts.
- **P7351 Texas Western Products System** (Enterprise; Gulf Coast to West Texas, New Mexico and Utah by conversion and reversal of existing pipe): get start date by stage, terminals, capacity and ends. It reuses pipe from the Mid-America and Chaparral systems, so flag double-counted length.
- **P6472 North System** and the former NuStar lines (**P6484 Corpus Christi Chemical, P6486 Houston 12-inch, P6492 Valley**): Sunoco LP bought NuStar in May 2024, so the owner may be out of date. Find the current holder in Sunoco LP's 10-K and the operator in the Texas Railroad Commission layer. The North System name has belonged to more than one company (Kinder Morgan and ONEOK's Conway to Chicago line; NuStar's own northern system): decide which pipe the 1,585 miles and 134,000 bpd describe before you add any ref.
- **P2647 Point Thomson**: ExxonMobil handed operations to Hilcorp; check the owner and operator (Harvest Alaska may hold the pipeline company).

STATUS AND DUPLICATE TESTS go in the validity record. Never stage a deletion.

SOURCE LADDER.
1. **SEC filings.** EDGAR full-text search: `https://efts.sec.gov/LATEST/search-index?q=%22Plantation+Pipe+Line%22&forms=10-K` (swap the phrase). Read with `python scripts/fetch.py <url> --text`. Newest fiscal year wins: Kinder Morgan, ONEOK, Phillips 66, Enterprise, Sunoco LP, Energy Transfer, HF Sinclair, MPLX. Older NuStar, Magellan, TEPPCO, Buckeye and Holly Energy Partners 10-Ks give miles, diameters and capacities by line.
2. **Regulators:** FERC orders and tariffs, California PUC, State Fire Marshal, Washington UTC, Pennsylvania PUC, Texas Railroad Commission layer 13 (diameter, miles, operator; no capacity), Alaska State Pipeline Coordinator.
3. **Operator pages and press releases**, live or Wayback.
4. **Trade press:** Oil & Gas Journal, Reuters, Argus, RBN, Hart. Oil and Gas Watch through `url_verifier`.
5. EIA and PHMSA totals are context for plausibility, never a ref for one pipeline.

OWNERS. Owner<N> is the lowest-level holder (the joint venture or operating company that holds the line), never a parent. Ignore every Parent column. Run `entity_lookup.py` and `entity_style.py` before staging an owner or operator. When a sale is reported, find a loadable source and stage the new owner. Owner shares are written "50.00%".

INDEPENDENCE. An operator page, the same operator's filing and a wire story of its press release are one origin. A status change needs two publishers to be green.

NOTES STYLE. Read `../gem-review-app/docs/notes_style.md`. Notes are for a person: short plain sentences, one idea each. Name the source by what it is ("Kinder Morgan's 2025 annual report"). Say what was not found, in words. No em-dashes, arrows or repo jargon.
