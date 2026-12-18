SCOPE: UNITED STATES oil (GOIT tab), slice GC1: Permian and Gulf Coast CRUDE trunks run by Plains, Energy Transfer (incl. Sunoco and Permian Express Partners), Enterprise (incl. Seaway) and Centurion. 46 rows, 45 operating and 1 proposed (P7348 Blue Marlin / Stingray conversion). **LEAN PASS** (your contract's LEAN PASS section binds). Status review is on for every row. The LIQUIDS ADDENDUM at the end of your contract binds too: read it first.

WHY THIS BATCH EXISTS. A national-lab energy-systems model needs state-to-state crude capacity. What matters, in order: Capacity (with unit and the right scope), StartState/Province and EndState/Province, Diameter, Pressure, status of expansions, then routes. Background: `docs/liquids/README.md` (read the "Pilot results" section only).

WHAT IS OWED.
- Every `MISSING_REF` unit (rule 4e): the value is on the sheet, so find the document that states it and stage `REFS_ADDED` with the SAME value, or a sourced change when the sources clearly disagree, or `UNRESOLVED` saying what you searched.
- `MISSING_VALUE` units for **Capacity and Diameter** are owed in this batch (the model needs them). Other blanks (Pressure, Cost, Proposal, Construction, FuelSource and the rest) are deferred: stage one only if a page you already opened states it.
- One status record and one validity record per row.

CAPACITY TRAPS (read before staging any capacity).
- **Expansion rows carry the INCREMENT, not the new total.** Rows named Expansion 1/2, Expansion Project 1/2, Capacity Expansion, Reversal, Twin, Phase II/III/IV, Avalon Extension, Pipeline 3, Midland-to-ECHO 1 (P3212 is a 45,000 bpd add-on to P2672) hold what that project added. A source saying "system capacity is now 670,000 bpd" is not a ref for a 90,000 bpd expansion row unless it also states the increment. Say which figure it is in the note.
- **System totals are not segment capacities.** Plains and Enterprise 10-Ks often give one figure for a whole system (Basin, Cactus, Permian Long-Haul, Midland-to-ECHO). Match the figure to the segment the row describes; a system-only figure is partial (tier low or medium, note it).
- **Nameplate vs current vs after-expansion.** Stage the figure the source states, in its own unit (bpd, b/d, Mb/d, MBbl/d, thousand barrels per day), and name which one it is.
- **Expansion with no new pipe** (pump stations, drag reducer, reversal): `LengthKnown = 0` and Diameter blank, per the hard requirement. Do not stage the mainline's diameter onto it.
- Diameter cells can hold several values ("20, 24"). A source supporting one part means look for the others, never rewrite the cell to one value.

ALREADY STAGED, NOT APPLIED (do not contradict without new evidence; cite the same documents if they still load):
- Permian Express I–IV (P0113, P2581, P2660, P2661): `batches/united-states-oil/staging/update-permian-express/staged_updates.json` (June 2026). It proposes PE1 capacity 200,000 to 150,000 bpd (now on the sheet), PE2 start Wichita Falls to Midland, PE4 zeroed as an expansion. Read it before researching these four.
- Medallion system capacity (200,000 bpd) covers the whole Delaware crude system, not one line (pilot finding).

SOURCE LADDER (try in this order; the pilot found these productive).
1. **SEC filings.** EDGAR full-text search: `https://efts.sec.gov/LATEST/search-index?q=%22Cactus%20II%22&forms=10-K` (swap the phrase; also try 10-Q and 8-K). Read with `python scripts/fetch.py <url> --text`. Plains All American (and Plains GP), Energy Transfer LP, Enterprise Products Partners and Sunoco LP 10-Ks have per-pipeline tables (miles, capacity, ownership). The 10-K for the newest fiscal year wins; an older one may sit beside it.
2. **Texas Railroad Commission pipeline layer** (layer 13 = crude, products, NGL; no auth). It gives operator, system, subsystem, DIAMETER, T-4 permit and permit miles, never capacity or pressure. Query and cite the query URL (the bare layer URL fails the verifier):
   `https://gis.rrc.texas.gov/server/rest/services/rrc_public/RRC_Public_Viewer_Srvs/MapServer/13/query?where=SYSTEM_NAME+LIKE+%27%25CACTUS%25%27&outFields=OPERATOR,SYSTEM_NAME,SUBSYSTEM_NAME,DIAMETER,T4PERMIT,T4PERMIT_MILES,COMMODITY_DESCRIPTION&returnGeometry=false&returnDistinctValues=true&f=json`
   (verified 2026-12-18: Cactus = 20 in, permit 10591; Cactus II = 26 in, permit 10590, McCamey to Gardendale to McMullen to Ingleside). The layer names the system the operator registered, which may differ from the GEM name; tie a feature to the row by operator plus subsystem endpoints. A Texas diameter from this layer is a validated ref when the system and endpoints match.
3. **Operator pages and press releases**, live or Wayback: plains.com, energytransfer.com, enterprise.com (and the Seaway site), sunocolp.com, Centurion. Open-season and in-service releases state the increment for expansions.
4. **FERC** orders and tariffs (find through eLibrary or a search; guessed FERC URLs 404). Useful for interstate rows (Seaway, Basin, Centurion, Red River, Mid-Valley, ETCOP, Bayou Bridge phase 1). Form 6 page 700 barrels are throughput, never capacity.
5. **Trade press**: Oil & Gas Journal, Reuters, Argus, Hart Energy, Pipeline & Gas Journal (often walled; try Wayback), Oil and Gas Watch (read through `url_verifier`).
6. EIA petroleum tables and PHMSA data are context for plausibility, never a per-pipeline ref.

ROW-SPECIFIC TRAPS.
- **P6493 Dos Países (Burgos)** and **P6491 Laredo** are NGL and products lines into Mexico (Tamaulipas). Keep the Fuel as on the sheet. Only the US end is ours to source; do not change EndState/Province off a US source that does not name the Mexican end.
- **P0119 Poseidon** has a blank StartState/Province because it starts offshore in federal Gulf waters. Do not invent a state. If a source names the start platform or block, put it in the note.
- **P7348 Blue Marlin Offshore Port / Stingray converted pipeline** is proposed (Energy Transfer deepwater export port, MARAD/USCG license). Status review: check the newest license docket and company statements; apply the dormancy rule (rule 2) if it has gone quiet.
- **P0072 Energy Transfer Crude Oil Pipeline** (Patoka, Illinois to Nederland, Texas) starts in Illinois; check the scope of any capacity figure, since several segments and phases share the name. **P0097 Mid-Valley** runs Texas to Michigan; check its status and owner news from the last three years.
- **P0398 Delaware Basin Pipeline** and **P2663 Delaware Basin Oil Pipeline** may be the same asset under two names, and **P0064 / P2528 Eagle Ford JV** are a mainline plus its expansion. Run the duplicate test in your validity record; never stage a deletion, flag it.
- **P2645 Avalon** and **P2596 Rancho I** have blank capacity and blank diameter: owed fills.
- **P2595 Rancho II** at 1,000,000 bpd looks like a system or terminal figure; check it is the line's capacity.

OWNERS. Owner<N> is the lowest-level holder (the JV or operating company that holds the line, e.g. Seaway Crude Pipeline Company LLC, Permian Express Partners LLC), never a parent. Ignore every Parent column. Use `entity_lookup.py` and `entity_style.py` before staging an owner or operator.

INDEPENDENCE. One origin: an operator page plus the same operator's 10-K plus a wire story of its press release. Two origins: operator or 10-K plus RRC layer, a FERC filing, a state permit, or trade press with its own reporting. A status change needs two publishers to be green.

GEM.WIKI. Open every harvested wiki citation your row has first, as your contract says (never cite the wiki itself). If the batch has no harvested pool, go straight to the ladder above.

NOTES STYLE. Notes are for a person: short plain sentences, one idea each. Name the source by what it is ("Plains All American's 2025 annual report"). Say what was not found, in words. No em-dashes, arrows or repo jargon.
