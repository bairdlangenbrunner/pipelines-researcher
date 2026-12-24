SCOPE: UNITED STATES natural gas liquids (NGL) rows on the GOIT oil/NGL tab, Texas and Permian slice. 33 rows. **LEAN PASS** (your contract's LEAN PASS section binds). Status review is on for every row. The LIQUIDS ADDENDUM at the end of your contract binds too: read it first.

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
- **BANGL (P2679 mainline, P6523 expansion).** MPLX was reported buying out its partners in 2025: check the current holder. The expansion is reported as 250,000 to 300,000 bpd: check progress and date. Fill both ends.
- **EPIC NGL (P2675, P6525).** Phillips 66 was reported closing its purchase in 2025 and may have renamed the line. Check owner, new name, and what each expansion stage added and when; the sheet says 75,000 bpd under construction with a 2025 date. The mainline row starts in "Loving, New Mexico": check whether that is the New Mexico town or Loving County, Texas.
- **Sand Hills (P3592 and expansions P3593, P3835 to P3839).** Holder may be DCP Sand Hills Pipeline, LLC. Phillips 66 took DCP private in 2023. The expansion order and dates look mixed (Expansion 1 dated 2018, Expansion 2 dated 2016): build the capacity timeline from DCP's filings and check that the increments add up without double counting.
- **Grand Prix (P3824, P2678, P2691, P3822, P3823) and Daytona (P6524).** Targa bought out its Grand Prix partners in 2022 and 2023: check the holder. Each leg has its own capacity. P2678 says it ends in "Conway, Oklahoma": Conway is in Kansas, so check. P3823 and P2678 may overlap.
- **P7991 Speedway** (Targa). Check construction progress, start date, diameter, length, and initial against ultimate capacity.
- **Bahia (P6521) and Cowboy Connector (P7994).** Enterprise and ExxonMobil. Check in-service date, ownership shares, and whether the later expansion to about 1,000,000 bpd is a separate increment from the 92-mile extension. The extension's start and end may be swapped by flow direction.
- **Lone Star Express (P2694, P2687).** Energy Transfer. The base 507,000 bpd may already mix lines. The expansion's 352 miles of 24-inch joins the 30-inch line south of Fort Worth: check. Look for later Energy Transfer Permian NGL expansions that have no row.
- **West Texas LPG (P3840, P3841, P3842, P6522).** ONEOK. Check whether it now owns all of the partnership and whether the loop finished in 2024 or 2025, with the system total after it. The end state "New Mexico" on P3840 looks wrong.
- **Chaparral (P3595) and Quanah (P3596).** Enterprise. Part of Chaparral moved into the Texas Western Products System (P7351). Check whether Chaparral is idle, converted or partly in NGL service, and how many miles remain.
- **P2612 Seminole Red.** Enterprise moved a Seminole line to crude (Midland to ECHO 2) and later announced it was going back to NGL. Decide which pipe this row describes and its current service.
- **P3594 Shin Oak.** Enterprise and Kinetik. Joint venture company name, capacity after expansion, start point Orla.
- **P6505 Leveret and P6504 Rio Grande (Hobbs East).** Rio Grande Pipeline crosses to Mexico near El Paso or runs Odessa to Mexico: check ends, holder (Rio Grande Pipeline Company LLC) and shares.
- **P6502 Skelly-Belvieu.** Check miles, holder and shares, and the end state.

SOURCE LADDER.
1. **SEC filings.** EDGAR full-text search: `https://efts.sec.gov/LATEST/search-index?q=%22Sand+Hills+pipeline%22&forms=10-K` (swap the phrase). Read with `python scripts/fetch.py <url> --text`. Newest fiscal year wins: Enterprise (its NGL pipeline table gives miles, ownership and states), ONEOK, Energy Transfer, Phillips 66, Targa, MPLX, Williams, Kinder Morgan, Western Midstream, Kinetik. Older DCP Midstream, EnLink, Sunoco Logistics and TEPPCO filings give miles, diameters and capacities by line.
2. **Regulators:** FERC orders and tariffs; Texas Railroad Commission layer 13, where NGL is listed as "Highly Volatile Liquid" (diameter, miles, operator, system name; no capacity); Pennsylvania PUC and DEP; Ohio and Michigan commissions; Canada Energy Regulator for cross-border lines.
3. **Operator pages, system maps and press releases**, live or Wayback.
4. **Trade press:** Oil & Gas Journal, Reuters, Argus, RBN, Hart. Oil and Gas Watch through `url_verifier`.
5. EIA and PHMSA totals are context for plausibility, never a ref for one pipeline.

INDEPENDENCE. An operator page, the same operator's filing and a wire story of its press release are one origin. A status change needs two publishers to be green.

NOTES STYLE. Read `../gem-review-app/docs/notes_style.md`. Notes are for a person: short plain sentences, one idea each. Name the source by what it is ("Enterprise's 2025 annual report"). Give the full web address and where on the page the value is. Say what was not found, in words. No em-dashes, arrows, repo jargon or script output.
