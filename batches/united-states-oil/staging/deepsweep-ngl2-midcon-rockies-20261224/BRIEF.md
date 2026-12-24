SCOPE: UNITED STATES natural gas liquids (NGL) rows on the GOIT oil/NGL tab, Midcontinent and Rockies slice. 34 rows. **LEAN PASS** (your contract's LEAN PASS section binds). Status review is on for every row. The LIQUIDS ADDENDUM at the end of your contract binds too: read it first.

WHY THIS BATCH EXISTS. The data feeds an energy-systems model that needs state-to-state capacity. What matters, in order: Capacity (with unit and the right scope), StartState/Province and EndState/Province, Diameter, Length, status of in-development lines and expansions, then routes.

WHAT IS OWED.
- Every `MISSING_REF` unit (rule 4e): find the document that states the value and stage `REFS_ADDED` with the SAME value, or a sourced change when the sources clearly disagree, or `UNRESOLVED` saying what you searched.
- `MISSING_VALUE` units for **Capacity, Diameter, Length and the start and end locations**. A blank **StartState/Province or EndState/Province** is owed too, staged with that row's `StartLocation [ref]` or `EndLocation [ref]` unit when a source names the terminus. Other blanks are deferred: stage one only if a page you already opened states it.
- One status record and one validity record per row.

WIKI CITATIONS FIRST. Open every citation already harvested for your row (`wiki_citations.json`, pre-screened by `wiki_prepass.py`) before you search. Do not open gem.wiki yourself: its pages are already saved in the staging folder. Never cite gem.wiki, never edit a wiki page. A failed fetch goes through `python scripts/fetch.py <url> --head 20000`, then a Wayback copy, before you call it unreadable.

UNITS. Stage length and capacity in the unit the source states. If the sheet holds a km conversion of a miles figure and a validated ref states miles, stage the change back to miles.

CAPACITY TRAPS.
- **Expansion rows carry the INCREMENT, not the system total.** Say in the note what the total was before and after.
- **Capacity differs by leg**, and Y-grade lines telescope. Say which leg a figure belongs to.
- A throughput ("transported 340,000 bpd in 2025"), a system total, a fractionator capacity and a contracted volume are not a line's capacity. Never stage one as a capacity.
- A capacity stated "expandable to" is not the current capacity.
- A network row may have no single capacity. Leave it unresolved and say so rather than forcing one.

OWNERS. Owner<N> is the lowest-level holder (the joint venture or operating company that holds the line), never a parent. Ignore every Parent column. Run `entity_lookup.py` and `entity_style.py` before staging an owner or operator. When a sale is reported, find a loadable source and stage the new owner. Owner shares are written "50.00%". Many of these lines changed hands in 2023 to 2026, so check each owner against the newest filing.

STATUS AND DUPLICATE TESTS go in the validity record. Never stage a deletion. A proposal last heard of more than two years ago meets the shelved test, more than four the cancelled test (year = newest dated source plus 2 or 4).

ROW LEADS. These are leads from memory to check, not facts to stage. Nothing below is evidence.
- **Mid-America Pipeline System (P6506 to P6517, twelve rows, nearly all blank).** Enterprise. The rows came from a system map: East Leg, West Leg, South Leg and Conway gathering. Enterprise's filings describe the system as Rocky Mountain, Conway North, Conway South and Conway pipelines with miles and capacity by part. Match each row to a real part before using a figure, and say which one. Old TEPPCO, Williams (Mid-America was a Williams company until 2002), Mapletree and Enterprise filings, FERC tariffs and safety board reports name lines, diameters and ends. Most useful: start and end states for every row, then miles and diameter. Start or end states read only from a map picture are a location source if the map names the place.
- P6513 and P6511 are loops: check they are not the same pipe as P6512 and P6510. Part of the Rocky Mountain leg moved into the Texas Western Products System (P7351): say so where a source does.
- **P6515 Conway to Bushton and P6516 El Dorado (Mid-America), P6471 Conway Bushton System, P6470 Conway Line.** Different companies' lines may run between the same Kansas towns. Decide whether any two rows are the same pipe.
- **P7992 Double H conversion to NGL.** Kinder Morgan. An earlier review found signs that it is already in service: settle the status with two publishers, the date, capacity and the new operating name. The crude row for the same pipe is P0063.
- **Elk Creek (P7287, P7317), Bakken NGL (P2695, P2688).** ONEOK. Check the Elk Creek total after expansion (435,000 bpd or another figure) and that the increment is right. Bakken NGL ends at Overland Pass in Colorado, so the end state "North Dakota" looks wrong.
- **Arbuckle (P6520), Arbuckle II (P2690, P2677), Sterling (P6519).** ONEOK. Arbuckle II starts in Oklahoma by ONEOK's own release, so the start state "Kansas" looks wrong. Sterling shows a capacity of "386.00 bpd", which must be a unit or column mistake: find the real figure and its unit. Three Sterling lines share one row: say what each one is and where it runs.
- **Overland Pass (P7322, P7323, P7324).** Williams operates, ONEOK holds half: check shares. Check whether Extension 2 starts at Keota and what each extension carries.
- **Front Range (P2692, P2682) and Texas Express (P2693, P2683).** Joint ventures of Enterprise, Phillips 66 (formerly DCP) and Western Midstream. The Texas Express expansion says it starts in Pennsylvania, which must be wrong. Front Range needs a base capacity, a diameter, and ends in both rows.
- **P2685 Bluestem.** Williams. Conway or McPherson, Kansas to Kingfisher County, Oklahoma. **P6424 Chisholm.** Kingfisher, Oklahoma to Conway, Kansas: find the owner; shares may have been sold.
- **P6423 North Lines System.** Nothing is filled. Work out whose system it is from the saved wiki page's outside citations, then treat it as an existence question if no independent source names it.
- **P6555 Vantage.** Pembina. North Dakota to Empress, Alberta. This is a cross-border row, so keep km.

SOURCE LADDER.
1. **SEC filings.** EDGAR full-text search: `https://efts.sec.gov/LATEST/search-index?q=%22Sand+Hills+pipeline%22&forms=10-K` (swap the phrase). Read with `python scripts/fetch.py <url> --text`. Newest fiscal year wins: Enterprise (its NGL pipeline table gives miles, ownership and states), ONEOK, Energy Transfer, Phillips 66, Targa, MPLX, Williams, Kinder Morgan, Western Midstream, Kinetik. Older DCP Midstream, EnLink, Sunoco Logistics and TEPPCO filings give miles, diameters and capacities by line.
2. **Regulators:** FERC orders and tariffs; Texas Railroad Commission layer 13, where NGL is listed as "Highly Volatile Liquid" (diameter, miles, operator, system name; no capacity); Pennsylvania PUC and DEP; Ohio and Michigan commissions; Canada Energy Regulator for cross-border lines.
3. **Operator pages, system maps and press releases**, live or Wayback.
4. **Trade press:** Oil & Gas Journal, Reuters, Argus, RBN, Hart. Oil and Gas Watch through `url_verifier`.
5. EIA and PHMSA totals are context for plausibility, never a ref for one pipeline.

INDEPENDENCE. An operator page, the same operator's filing and a wire story of its press release are one origin. A status change needs two publishers to be green.

NOTES STYLE. Read `../gem-review-app/docs/notes_style.md`. Notes are for a person: short plain sentences, one idea each. Name the source by what it is ("Enterprise's 2025 annual report"). Give the full web address and where on the page the value is. Say what was not found, in words. No em-dashes, arrows, repo jargon or script output.
