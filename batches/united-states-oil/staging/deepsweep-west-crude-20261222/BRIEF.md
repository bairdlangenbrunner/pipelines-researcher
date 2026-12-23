SCOPE: UNITED STATES oil (GOIT tab), slice West: Rockies (Wyoming, Montana, Colorado DJ Basin, Utah), California and Alaska crude lines. 33 rows: 30 operating, 2 under construction (P1292 Pikka sales line, P3668 Willow sales line), 1 proposed (P7997 Bridger Pipeline Expansion). **LEAN PASS** (your contract's LEAN PASS section binds). Status review is on for every row. The LIQUIDS ADDENDUM at the end of your contract binds too: read it first.

WHY THIS BATCH EXISTS. A national-lab energy-systems model needs state-to-state crude capacity. What matters, in order: Capacity (with unit and the right scope), StartState/Province and EndState/Province, Diameter, Pressure, status of in-development lines and expansions, then routes. Background: `docs/liquids/README.md` ("Pilot results" section only).

WHAT IS OWED.
- Every `MISSING_REF` unit (rule 4e): the value is on the sheet, so find the document that states it and stage `REFS_ADDED` with the SAME value, or a sourced change when the sources clearly disagree, or `UNRESOLVED` saying what you searched.
- `MISSING_VALUE` units for **Capacity, Diameter and Length** are owed in this batch. A blank **StartState/Province or EndState/Province** is owed too: stage it with that row's `StartLocation [ref]` or `EndLocation [ref]` unit when a source names the terminus. Other blanks are deferred: stage one only if a page you already opened states it.
- One status record and one validity record per row.

ROWS WITH ALMOST NOTHING. **P6541 Poplar, P6542 Four Bears, P6543 Parshall Gathering, P6544 Powder River System** are Bridger and related systems with every endpoint, capacity, diameter and length blank. Fill what a source states. Poplar and Four Bears run in Montana and North Dakota; Parshall is in North Dakota; check each. Classification test: a system that is only field gathering is flagged in the validity record (in scope only as the sheet already tracks it), never deleted. Same test for P0345 Powder River Basin Pipeline and P3827 Powder River Express.

CAPACITY TRAPS (read before staging any capacity).
- **Expansion and extension rows carry the INCREMENT or their own figure, not the system total** (P2515 Pony Express Carpenter Expansion, P2725 Pony Express Northeast Colorado Lateral, P2041 Taproot Baja Rattlesnake Extension, P7997 Bridger Pipeline Expansion).
- **TAPS (P0135)**: 2,136,000 bpd is the original design peak; today's throughput is near 470,000. Capacity stays the design or current nameplate a source states; throughput is not capacity. Name which one in the note.
- **North Slope feeders (P7427 Kuparuk, P7428 Alpine, P7429 Endicott, P7982 Badami, P7983 Northstar, P1292 Pikka, P3668 Willow)**: capacities and lengths come from Alaska right-of-way leases and State Pipeline Coordinator's Section documents and BLM or Army Corps environmental reviews. Diameter cells hold several values ("18, 24, 16"): find refs for each part.
- **P0116 Platte** runs Casper, Wyoming, to Wood River, Illinois; 164,000 is a figure to check against the current Platte description. P2583 Platte Expansion is in another batch.
- **P7372 Pacific Pipeline reactivation (Lines CA-324 and CA-325)**: Sable Offshore restarted the Santa Ynez Unit lines in 2025 amid court and state permit fights. Check the newest status carefully (operating, idled or halted by a court order); a status change needs two publishers to be green. Capacity is blank: fill it if a source states it.
- **P0110 Plains West Coast Pipeline** is a system label; find out which lines it covers and flag the scope in the validity record if a source shows it is several pipes.

STATE ENDPOINTS AND TERMINI.
- Many rows have a state but no place (P0129, P0345, P0386, P2041, P2654, P2658, P2659, P2725, P3827, P0360, P0110). Fill StartLocation and EndLocation from a source naming the terminal or town.
- **P0129 Silvertip** reads Wyoming to Montana: check the direction and ends (Bridger's line into the Billings-area refineries).
- **P0078 SLC Oil Pipeline** and **P0079 Frontier Oil Pipeline** both reference Frontier Station: check that the two rows describe two pipes, and the Utah ends (Salt Lake City refineries).
- **P2659 Western Corridor** combines Glacier, Beartooth and Big Horn: a system row; capacity 25,000 for 1,012 miles of mixed lines is suspect. Check each part and say which figure belongs to which line.

STATUS AND DUPLICATE TESTS (validity record; never stage a deletion).
- **P0386 Taproot Baja Main Line vs P2041 Rattlesnake Extension**: the Baja row was moved to the oil tab on 2026-12-21 after a merge; its route was just drawn from Colorado's produced-water and crude map. Check figures only; do not reopen the move.
- **P2515 / P2725 Pony Express rows vs P0117** (P0117 is in another batch).
- **P0123 Saddlehorn vs P2503 ARB Freedom, P2654 Badger, P2658 Matador**: DJ Basin feeders into Platteville; check none is a segment of another.
- **P1292 Pikka and P3668 Willow** (construction): check progress and first-oil dates (Pikka first oil was targeted for 2026; Willow for about 2029).
- **P7997 Bridger Pipeline Expansion** (proposed): check the announcement, route ends (Montana or North Dakota to Guernsey, Wyoming, per reports), FID and status.

SOURCE LADDER (try in this order).
1. **SEC filings.** EDGAR full-text search: `https://efts.sec.gov/LATEST/search-index?q=%22Saddlehorn%22&forms=10-K` (swap the phrase; also 10-Q, 8-K). Read with `python scripts/fetch.py <url> --text`. Useful here: Plains All American (Plains West Coast, Saddlehorn share, Cactus not here), Tallgrass filings to 2019 (Pony Express), Western Midstream (Saddlehorn, DJ Basin), Sable Offshore (Pacific Pipeline), ConocoPhillips (Alpine, Kuparuk, Willow), Hilcorp is private, Santos (Pikka; ASX reports), HF Sinclair and Holly Energy Partners (SLC, Frontier), Phillips 66 (Platte through its share history), Marathon (Kenai, Cook Inlet). The newest fiscal year wins.
2. **Regulators**: Alaska Department of Natural Resources State Pipeline Coordinator's Section (right-of-way leases), Regulatory Commission of Alaska tariffs, BLM and Army Corps environmental reviews (Willow, Pikka), California State Fire Marshal and California Coastal Commission and court filings (Pacific Pipeline), Santa Barbara County, Wyoming Public Service Commission, Montana DEQ, Colorado ECMC, FERC tariffs for interstate lines.
3. **Operator pages and press releases**, live or Wayback (Bridger, True Companies, Tallgrass, Alyeska).
4. **Trade press**: Oil & Gas Journal, Reuters, Argus, RBN, Alaska Journal of Commerce, Anchorage Daily News, Petroleum News, Noozhawk and Santa Barbara Independent for Sable, Casper Star-Tribune and Billings Gazette for the Rockies; Oil and Gas Watch through `url_verifier`.
5. EIA and PHMSA data are context for plausibility, never a per-pipeline ref.

OWNERS. Owner<N> is the lowest-level holder (the JV or operating company that holds the line), never a parent. Ignore every Parent column. Use `entity_lookup.py` and `entity_style.py` before staging an owner or operator. TAPS owners changed (BP sold its Alaska share to Hilcorp in 2020; Harvest Alaska holds it); check shares in the current Alyeska ownership.

INDEPENDENCE. One origin: an operator page plus the same operator's annual filing plus a wire story of its press release. Two origins: operator or filing plus a regulator record, or trade press with its own reporting. A status change needs two publishers to be green.

GEM.WIKI. Open every harvested wiki citation your row has first, as your contract says (never cite the wiki itself). If the batch has no harvested pool, go straight to the ladder above.

NOTES STYLE. Notes are for a person: short plain sentences, one idea each. Name the source by what it is ("Alyeska's 2025 fact book"). Say what was not found, in words. No em-dashes, arrows or repo jargon.
