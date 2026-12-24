SCOPE: UNITED STATES natural gas liquids (NGL) rows on the GOIT oil/NGL tab, Gulf Coast and eastern slice. 28 rows. **LEAN PASS** (your contract's LEAN PASS section binds). Status review is on for every row. The LIQUIDS ADDENDUM at the end of your contract binds too: read it first.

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
- **ATEX (P2689, P3680, P2676).** Enterprise. Washington County, Pennsylvania to Mont Belvieu, Texas. Get the base capacity, each expansion's increment, and miles in miles. Much of it is reused TEPPCO products pipe, so note double-counted length with P6489.
- **Mariner East (P3872 Mariner East 1, P2452 Mariner East 2) and Mariner West (P6494).** Energy Transfer through Sunoco Pipeline L.P. Mariner East 1 has nothing filled: ends, miles, 8-inch diameter, capacity, start year. Mariner East 2 and 2X are two pipes: say which one the figures describe and whether 2X needs its own row. Mariner West ends in Michigan at the Canadian border near Sarnia: fill the end.
- **Cajun-Sibon (P6497, P6490, P6498).** EnLink was bought by ONEOK in 2025. Check the current holder. Fill the base system and check that the phase totals add up.
- **Dow Gulf Coast, Seadrift (P6500), P6480 EZ Line, P3831 Baymark, P6488 Aegis.** Ethane or ethylene lines on the Gulf Coast. Use the Texas Railroad Commission layer for diameter, miles and operator. Baymark is ethylene, a petrochemical: say so in the validity record and leave the scope call to a person. Aegis was extended and expanded: check miles, shares and capacity.
- **P6476 Dixie.** Mont Belvieu to North Carolina through seven states. Capacity by leg, holder, ends.
- **P6479 Tri-States.** Mississippi to Louisiana by most accounts: fill the ends; holder and shares.
- **P6518 Black Lake.** Cotton Valley area of Louisiana to Mont Belvieu. Holder, capacity, diameter.
- **P2684 EPIC Purity.** Phillips 66 bought the EPIC NGL business in 2025: check that this line was part of it.
- **P2680 Falcon.** Two legs, Ohio and Pennsylvania, to the Monaca plant. Check the holder company, 97 against 98 miles, and which diameter belongs to which leg.
- **P2639 Utopia.** Kinder Morgan operates. Harrison County, Ohio to Windsor, Ontario ("Winsor" on the sheet is a misspelling). Find the lowest-level holder and restore the miles figure for the part a source states in miles only if the source covers the whole line; cross-border rows keep km otherwise.
- **Ambassador (P3828, P3829, P3830).** Michigan. NGL Supply Wholesale bought it from Buckeye or another seller. Check that the two reversal phases happened, whether they add any capacity, and whether a later sale was reported.
- **P6495 Panola and P6496 San Jacinto.** East Texas, Enterprise. Panola is a joint venture: holder and shares, miles after the expansion, capacity.
- **P2681 Revolution.** Butler County, Pennsylvania. The figures may belong to the gas gathering line of the same name: check that the Y-grade line exists, its miles and its diameter.
- **P6332 South Texas NGL Pipeline System.** Enterprise. Nothing is filled. Miles, ends and parts from Enterprise's filings.
- **P6554 Genesis Pipeline System and P6530 Liberty NGL Pipeline.** Almost nothing is filled. Work out what they are; Liberty may be a western Pennsylvania MarkWest or Sunoco line, or a duplicate of Mariner West. Treat each as an existence question if no independent source names it.

SOURCE LADDER.
1. **SEC filings.** EDGAR full-text search: `https://efts.sec.gov/LATEST/search-index?q=%22Sand+Hills+pipeline%22&forms=10-K` (swap the phrase). Read with `python scripts/fetch.py <url> --text`. Newest fiscal year wins: Enterprise (its NGL pipeline table gives miles, ownership and states), ONEOK, Energy Transfer, Phillips 66, Targa, MPLX, Williams, Kinder Morgan, Western Midstream, Kinetik. Older DCP Midstream, EnLink, Sunoco Logistics and TEPPCO filings give miles, diameters and capacities by line.
2. **Regulators:** FERC orders and tariffs; Texas Railroad Commission layer 13, where NGL is listed as "Highly Volatile Liquid" (diameter, miles, operator, system name; no capacity); Pennsylvania PUC and DEP; Ohio and Michigan commissions; Canada Energy Regulator for cross-border lines.
3. **Operator pages, system maps and press releases**, live or Wayback.
4. **Trade press:** Oil & Gas Journal, Reuters, Argus, RBN, Hart. Oil and Gas Watch through `url_verifier`.
5. EIA and PHMSA totals are context for plausibility, never a ref for one pipeline.

INDEPENDENCE. An operator page, the same operator's filing and a wire story of its press release are one origin. A status change needs two publishers to be green.

NOTES STYLE. Read `../gem-review-app/docs/notes_style.md`. Notes are for a person: short plain sentences, one idea each. Name the source by what it is ("Enterprise's 2025 annual report"). Give the full web address and where on the page the value is. Say what was not found, in words. No em-dashes, arrows, repo jargon or script output.
