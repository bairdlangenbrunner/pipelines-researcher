# Brief: Buckeye refined-products pipelines missing from GOIT (2026-12-18)

You are researching new rows for Global Energy Monitor's oil tracker (GOIT, the Oil/NGL tab). Baird asked to add the Buckeye Partners pipeline systems on Buckeye's public asset map (https://www.buckeye.com/what-we-do/asset-map) that GEM does not have. GEM already has Laurel Pipeline (P2739 and P3825); do not research Laurel. GEM's P0140 "Wood River Oil Pipeline" is a different, retired Koch crude line from Wood River to Minnesota; it is not the Buckeye Wood River products system.

Repo: the pipelines-researcher checkout. Batch dir: `batches/united-states-oil/staging/discovery-buckeye-20261218/`. Segment geometry from Buckeye's map and the facilities lying on each segment are in `source_geometry/segments_summary.json` and `source_geometry/segment_<slug>.geojson`. Map mileage is measured off Buckeye's drawn lines and is NOT a sourced length; never stage it as `LengthKnown`. It may go in the note as context ("Buckeye's map line measures about 397 miles").

Also read `docs/liquids/brief_addendum.md` (liquids rules, it wins over gas wording) and follow it.

## What to produce

For each segment you are given, one JSON object in this shape, written to `shards/<slug>.json` in the batch dir (a list, even for one segment):

```json
{
 "slug": "west-shore",
 "class": "new_row",
 "name": "<PipelineName> / <SegmentName or blank>",
 "values": {"PipelineName": "", "SegmentName": "", "OtherEnglishNames": "", "Status": "operating", "Fuel": "oil products (only)", "PipelineType": "transmission", "CountriesOrAreas": "United States", "StartCountryOrArea": "United States", "StartState/Province": "", "StartLocation": "", "EndCountryOrArea": "United States", "EndState/Province": "", "EndLocation": "", "Capacity": "", "CapacityUnits": "bpd", "LengthKnown": "", "LengthKnownUnits": "mi", "Diameter": "", "DiameterUnits": "in", "Pressure": "", "PressureUnits": "", "Owner": "<company> [100.00%]", "StartYear1": "", "RouteType": "Not mapped (but could be — route or endpoints are known)", "RouteAccuracy": "no route"},
 "refs": {"Status [ref]": ["url"], "Fuel [ref]": [], "Location [ref]": [], "Capacity [ref]": [], "Length [ref]": [], "Diameter [ref]": [], "Owner [ref]": [], "Start [ref]": []},
 "verifications": [{"url": "", "ok": true, "contains_value": true, "name_found": true, "note": "what you checked for on the page and found"}],
 "tier": "high|medium|low",
 "researcher_notes": "",
 "unresolved": [{"column": "Capacity", "searched": "what you searched and did not find"}]
}
```

Leave a value blank (and drop its `[ref]` key) when no source states it; list it under `unresolved` with what you searched. Never put a value without a ref, or a ref without a value. Leave `RouteType` and `RouteAccuracy` exactly as above (the route goes through a separate step from Buckeye's geometry).

## Rules that matter most

- **Status is mandatory with a Status [ref].** These are existing lines; a Buckeye page, tariff, PHMSA or state record, or recent news naming the line as in service is the ref. If you cannot settle status, say so in the note; do not guess.
- **Every URL is read in full by you.** Use `python scripts/fetch.py <url> --text` (it escalates through curl, TLS impersonation and a real-Chrome cookie; never set `LNGCT_NO_BROWSER`). For PDFs it extracts text. Grep the full text for the value. Then run `python scripts/url_verifier.py <url> --name "<pipeline name>" "<value1>" "<value2>"` (expected substrings after the URL; a substring miss is a screen, you make the call from the page text) on every URL you cite. A failed fetch goes through Wayback (`http://archive.org/wayback/available?url=...`) before you call a page unreadable; cite the copy you actually read.
- **A ref must name this pipeline (or this segment) and state the value.** A Buckeye-wide figure ("over 5,000 miles") is not a segment length. A system total is not a segment capacity.
- **Never cite GEM** (gem.wiki, globalenergymonitor.org). **Banned:** abarrelfull, theodora.com, yingdodo.com. Wikipedia is weak; prefer what it footnotes.
- **Original units.** Stage length in the unit the source states (mi stays mi). Capacity in the source's unit (bpd, b/d, Mb/d). Never convert into the staged value.
- **Owner<N> is the lowest-level owner holding the pipe** (e.g. the pipe line company or LLC that owns it, such as a joint venture), never a parent. If shares are known, give them like `Name [50.00%]; Name2 [50.00%]`. Ignore any Parent column entirely.
- **Fuel:** `oil products (only)` for gasoline, diesel, jet. `NGL, oil products` only if a source says the segment carries propane/butane/LPG too. Exact casing.
- **Diameter:** inches as the source states; several sizes go comma-separated ("8, 10, 12").
- **Pressure:** only a stated maximum operating pressure for this line, never derived. Expect it blank.
- **StartYear1:** the year the line (or its main part) went into service, from a source.
- **Locations:** StartLocation/EndLocation are named places (refinery, terminal, city); fill state fields from the same source.
- **Productive sources** (pilot 2026-12-11): Buckeye tariffs and tariff index (buckeye.com/wp-content/uploads/...), Buckeye "Connecting Facilities by Location" table, SEC filings of Buckeye Partners LP from before its 2019 take-private (EDGAR full-text search `https://efts.sec.gov/LATEST/search-index?q=%22<phrase>%22&forms=10-K`; use the User-Agent `fetch.py` sets), FERC orders and eLibrary, state commission and environmental filings, PHMSA enforcement and accident records naming the line, Wayback copies of old Buckeye "pipelines" pages (buckeye.com/BusinessOperations/... pre-2019), trade press. Buckeye's 10-Ks (2010 to 2018) described each pipeline system with miles, states and ownership shares: this is likely your best single source.
- **Searches:** keep to about 25 web searches per segment.

## Notes style (researcher_notes)

Plain English for a person: short sentences, one idea each. Name sources by what they are ("Buckeye's 2018 annual report"). No jargon (no "lane", "shard", "tier", "ref", "staged"). No em-dashes, no arrows, no parenthetical asides. Say what was not found, in words. Say what the capacity figure is (nameplate, current) and that map mileage is only a map measure.

## Finish

Return a short summary: per segment, the values you staged with their URLs, what stayed unresolved, and anything odd (for example a segment that should split, or that Buckeye only operates for someone else).
