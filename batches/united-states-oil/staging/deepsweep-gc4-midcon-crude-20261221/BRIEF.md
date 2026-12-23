SCOPE: UNITED STATES oil (GOIT tab), slice GC4: Midcontinent crude lines into and out of Cushing, Oklahoma (Kansas, Nebraska, Colorado and Wyoming feeders; Illinois to Cushing; Cushing to Texas and Tennessee; Oklahoma gathering systems). 30 rows: 29 operating, 1 under construction (P5395 Flanagan South Expansion). **LEAN PASS** (your contract's LEAN PASS section binds). Status review is on for every row. The LIQUIDS ADDENDUM at the end of your contract binds too: read it first.

WHY THIS BATCH EXISTS. A national-lab energy-systems model needs state-to-state crude capacity. What matters, in order: Capacity (with unit and the right scope), StartState/Province and EndState/Province, Diameter, Pressure, status of in-development lines and expansions, then routes. Background: `docs/liquids/README.md` ("Pilot results" section only). Cushing lines matter most here: they are the state-to-state links the model needs.

WHAT IS OWED.
- Every `MISSING_REF` unit (rule 4e): the value is on the sheet, so find the document that states it and stage `REFS_ADDED` with the SAME value, or a sourced change when the sources clearly disagree, or `UNRESOLVED` saying what you searched.
- `MISSING_VALUE` units for **Capacity, Diameter and Length** are owed in this batch. A blank **StartState/Province or EndState/Province** is owed too: stage it with that row's `StartLocation [ref]` or `EndLocation [ref]` unit when a source names the terminus. Other blanks are deferred: stage one only if a page you already opened states it.
- One status record and one validity record per row.

CAPACITY TRAPS (read before staging any capacity).
- **Expansion rows carry the INCREMENT, not the new total** (P1995 Glass Mountain Expansion, P2593 Pony Express Pump Upgrades, P2598 Red River Expansion, P2609 Saddlehorn Expansion, P2632 / P2633 / P2634 White Cliffs parallel and expansion lines, P2665 STACK Expansion, P5395 Flanagan South Expansion). A source giving the new system total is not a ref for the increment unless it states the increment.
- **System totals are not segment capacities.** Keystone figures (590,000 or 622,000 bpd and so on) are for the whole system or a phase; match the figure to the phase the row describes (P5136 Phase 2 Steele City to Cushing, P5156 Phase 3a Cushing to Nederland).
- **Nameplate vs current vs after expansion.** Stage the figure the source states, in its own unit, and name which one it is.
- **Expansion with no new pipe** (pump stations, drag reducer): `LengthKnown = 0` and Diameter blank, per the hard requirement. P2593 Pony Express Pump Upgrades carries 830 miles and 12 inches: check whether any new pipe was laid; if none, flag it in the validity record and stage `LengthKnown = 0` with the source.
- Diameter cells can hold several values ("22, 24"). A source supporting one part means look for the others, never rewrite the cell to one value.

STATE ENDPOINTS.
- Many rows have a state but no place (P0109 Ozark, P0394 Redbud, P1995, P2598, P2609, P2652, P2664, P2665, P5484, P7368). Fill StartLocation and EndLocation when a source names the terminal or town.
- **P0060 Diamond**: start is Cushing, Oklahoma; end is Valero's Memphis refinery, Tennessee. The sheet's StartLocation names three producing regions, which is a description, not a place. Stage `Cushing` with a source and keep the regions in the note.
- **P0090 Jayhawk**: Holdrege, Nebraska to Texas looks wrong. Jayhawk is a Kansas crude gathering and trunk system (CHS, to the McPherson refinery). Check both ends and the 1,000-mile length.
- **P7368 Glass Mountain Western Fork** reads Oklahoma to Texas. Check it.
- **P5156 Keystone Phase 3a** (Cushing to Nederland) has blank capacity and diameter: owed fills.

STATUS AND CLASSIFICATION TRAPS.
- **White Cliffs (P0139, P2632, P2633, P2634)**: one of the two 12-inch White Cliffs lines was reported converted to NGL service in about 2024 (Energy Transfer). Check which row that is; a converted line keeps its row, and the change is a classification concern (Fuel) plus a note, not a deletion. Also check owners after Energy Transfer bought SemGroup's share.
- **P0124 Grand Mesa**: check the newest operating status and owner; reports since 2022 describe low volumes and a possible conversion.
- **P5395 Flanagan South Expansion** (construction): check whether it is in service.
- **P0394 Redbud and P5484 Black Coyote** are gathering systems (EnLink, bought by ONEOK in 2025). Classification test: a gathering system is in scope only if the sheet already tracks it as a trunk or transmission line; flag it in the validity record if it is only field gathering.

DUPLICATE TESTS (validity record; never stage a deletion).
- **P0075 Flanagan South** vs **P0134 Spearhead** (both Pontiac, Illinois to Cushing; separate pipes, check the figures do not swap).
- **P0117 Pony Express** vs **P2593** and GC3's P2585 Platteville Expansion.
- **P0083 / P1995 / P7368 Glass Mountain** rows.

SOURCE LADDER (try in this order).
1. **SEC filings.** EDGAR full-text search: `https://efts.sec.gov/LATEST/search-index?q=%22Saddlehorn%22&forms=10-K` (swap the phrase; also 10-Q, 8-K). Read with `python scripts/fetch.py <url> --text`. Most useful here: Plains All American (Diamond, Red River, Saddlehorn share, Cushing, Mississippian Lime), Energy Transfer (White Cliffs after SemGroup), MPLX (Ozark), Tallgrass filings up to 2019 (Pony Express), NGL Energy Partners (Grand Mesa, Glass Mountain history), Western Midstream (Saddlehorn, White Cliffs shares), Holly Energy Partners and HF Sinclair (Cushing Connect), ONEOK and EnLink (Redbud, Black Coyote), South Bow (Keystone; spun off from TC Energy in October 2024, files 40-F and annual reports), Enbridge (Flanagan South, Spearhead), CHS Inc (Jayhawk, Kaw), Navigator (Borger Express). The newest fiscal year wins.
2. **FERC** orders and tariffs for interstate lines (Keystone, Flanagan South, Spearhead, Pony Express, Saddlehorn, White Cliffs, Diamond, Red River, Grand Mesa). Find them through eLibrary or a search; guessed FERC URLs 404. Form 6 page 700 barrels are throughput, never capacity.
3. **State records**: Oklahoma Corporation Commission, Kansas Corporation Commission, Nebraska Public Service Commission (Keystone route), Colorado Energy and Carbon Management Commission. Texas Railroad Commission layer 13 for the Texas ends (query form in `docs/liquids/README.md`).
4. **Operator pages and press releases**, live or Wayback. Open-season and in-service releases state the increment for expansions.
5. **Trade press**: Oil & Gas Journal, Reuters, Argus, RBN Energy, Pipeline & Gas Journal (often walled; try Wayback), Oil and Gas Watch (read through `url_verifier`).
6. EIA petroleum tables and PHMSA data are context for plausibility, never a per-pipeline ref.

OWNERS. Owner<N> is the lowest-level holder (the JV or operating company that holds the line), never a parent. Ignore every Parent column. Use `entity_lookup.py` and `entity_style.py` before staging an owner or operator. Changes to check: Keystone from TC Energy to South Bow (2024); EnLink to ONEOK (2025); Enbridge rows list `Enbridge Inc`, so look for the holding pipeline company a source names.

INDEPENDENCE. One origin: an operator page plus the same operator's 10-K plus a wire story of its press release. Two origins: operator or 10-K plus a FERC filing, a state record, or trade press with its own reporting. A status change needs two publishers to be green.

GEM.WIKI. Open every harvested wiki citation your row has first, as your contract says (never cite the wiki itself). If the batch has no harvested pool, go straight to the ladder above.

NOTES STYLE. Notes are for a person: short plain sentences, one idea each. Name the source by what it is ("Plains All American's 2025 annual report"). Say what was not found, in words. No em-dashes, arrows or repo jargon.
