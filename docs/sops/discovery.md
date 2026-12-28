# SOP — Discover new pipelines

Find pipeline projects **not** in GOIT/GGIT and stage them as candidate new rows.
Reconciliation `Additions` (reference-only rows) feed directly into this SOP —
**but first try to match each one to an existing GEM pipeline under a different
name** (capture as `OtherEnglishNames`); only genuine misses become discoveries.

The search strategies and the route-research ladder are below (this SOP is their one
home; the original 4-phase methodology doc is archived in `docs/archive/`). Commands
(incl. the `country-discovery` workflow runner): `docs/workflows.md §4`.

## Inputs
- Region/country scope; whether to include early-stage proposals.

## Sequence
1. `scripts/refresh_csvs.sh`; build a dedup index of existing rows for the scope.
2. **Search strategies** (see "Search strategies" below): operator project pages;
   regulators (FERC/PHMSA/MARAD/BOEM/Texas RRC or national equivalents); EIA /
   government data; industry news (`"<country>" new oil pipeline <year>`);
   offshore/subsea FIDs; cross-border projects.
3. **"Sufficient information to add" threshold** — a candidate qualifies only with
   (a) an identified sponsor, (b) at least country + region/endpoint, and (c) a
   concrete step (MOU, FEED award, permit applied, tender). Below threshold → a
   `monitor_list` sheet, not a new row.
4. **Route / map research** (see "Route / map research" below; ladder values in
   `docs/reference/route_conventions.md`): official GIS first; else digitized visual
   maps; assign `RouteAccuracy` on the ladder; fill `RouteType`/`RouteNotes`/`Route
   [ref]`. (Capacity expansion, no new pipe → `Capacity expansion only` + `no route`.) **`RouteType` and `RouteAccuracy` are ALWAYS staged on every new row (Baird 2026-10-20, 93 US rows reached the sheet with both blank).** Nonzero length and no route found yet = `Not mapped (but could be — route or endpoints are known)` + `no route`; `Unavailable (cannot find route)` only after an exhaustive search (`route_creation.md` three-way sync). `check_discovery_staged.py` blocks a new row with either blank, off-vocabulary, or the pair out of agreement, and `append_new_rows.py` aborts on one.
5. Collect all GEM columns with verified `[ref]` URLs for each discovery. **`Status` is ALWAYS staged, with a `Status [ref]`, on every new row (Baird 2026-10-20, P8094 reached the sheet with none).** It is the most important field. If the evidence does not settle which status applies, do not guess and do not leave it blank: stop and ask Baird to look, naming the candidate, what the sources say and the statuses in play. A candidate with no settled status is never staged as a `new_row`, never appended. `check_discovery_staged.py` blocks a new row with a blank or off-vocabulary `Status`, and `append_new_rows.py` aborts on one. After the merge, run `scripts/ref_recheck.py --staging <run dir>`: since 2026-12-23 it also re-opens the refs on discovery candidates. Before that it skipped them, so older discovery runs were never link-checked by it.
6. `scripts/url_verifier.py` on all URLs; `scripts/entity_lookup.py` on every new
   owner/operator/parent — and write each owner in the ownership team's style it prints
   (`docs/reference/owner_style.md`).
7. **Notes** (`researcher_notes`, `recommendation`, `monitor_reason`) follow the shared guide `../gem-review-app/docs/notes_style.md` plus `docs/reference/notes_style.md`: a short first paragraph, then labeled sections of short lines, each source with its URL and where the value is. Stage `batches/<scope>/staging/<run>/staged_new.json`; build
   `…_<scope>_discovery.xlsx` (new rows green-tinted); `recalc.py`; present.

**Owner/operator refs on a new row have no tab home.** Owner/operator `[ref]`s live on the
ProjectID-keyed operators/owners tab, which doesn't yet have a row for a not-created discovery.
So a staged `Owner [ref]` is **dropped from the `<Cmdty>_NewRows` mirror but preserved in
`staged_new.json`**. When a batch is authorized for `scripts/append_new_rows.py` (`workflows.md` §4),
the script creates the operators/owners row with the new ProjectID and writes `Owner1` (+ `Owner1%`
when the staged owner carries a bracketed stake, `Name [60%]; Name2 [40%]`) and `Owner [ref]` there;
otherwise Baird adds it by hand after the new row gets a ProjectID.

## Search strategies

One pass per angle; the `country-discovery` workflow runs them as parallel agents.

**Seed leads are owed a disposition each.** Unmatched reference-dataset features (OSM/GulfPub
recon `DISCOVERY_CANDIDATE`s) are a list of named leads, not a search angle: a search agent handed
the list reports the seeds it can cite and silently skips the rest (Russia D2/D4/D5 2026-09-30 —
most seeds never surfaced). Pass them as the workflow's `args.seeds`; every one must end in the
seed ledger as `queued`, `matched` (PID), `monitor`, `dropped` (with why) or `already_handled`,
and the workbook's `<Cmdty>_SeedLedger` tab shows it. A seed with no disposition is unfinished work.

1. **Company project pages** — the major operators' sites for pipeline projects under
   development.
2. **Regulatory filings** — FERC, PHMSA, MARAD (US) or the national equivalent, for new
   pipeline applications.
   **Permit records of the plants a pipeline would feed** (Amalia, relayed by Baird 2026-10-20): a new gas power plant, especially one built for a data center, leaves an environmental assessment or impact statement (NEPA or the state equivalent), a construction or siting permit, an EPA record, state environmental agency and utility commission filings, and air permits (Title V, PSD, minor source). Each describes the fuel supply pipeline, its sponsor, size, length, interconnect and often a route map. The environmental assessment is the richest and is read first. Search these for every plant lead before concluding its pipeline cannot be found. Amalia's example (DM 2026-10-20): the USDA Rural Utilities Service environmental assessment for CIPCO's Hickory Grove Generating Station in Scott County, Iowa (March 2026, `rd.usda.gov/media/file/download/usda-rd-hickory-grove-generating-station-ea.pdf`) states the whole gas supply in its project description: about 2,100 feet of new 12 to 16 inch lateral and an interconnection station tying into the Northern Border pipeline, gas delivered by TC Energy, about 750 feet on a new easement, a horizontal directional drill under Hickory Creek, owner CIPCO or a contracted pipeline operator still to be decided, construction from Q1 2027 and operation by Q1 2030. None of that is on the plant's own web page or in GOGPT.
3. **EIA / government data** — the EIA petroleum pipeline projects database or the national
   equivalent.
4. **Industry news** — `"<country>" new oil pipeline <year>` and `"<country>" NGL pipeline
   construction` (and the gas equivalents), in-country languages included.
5. **Deepwater / offshore** — new subsea pipeline FIDs tied to field developments.
6. **Cross-border** — new crude/NGL/gas lines touching the country in either direction.

For each discovery collect every GEM column where data is available, with a verified
`[ref]` for every data point. **Aliases:** a pipeline known under several names (e.g.
Pacific Pipeline = Lines 901/903 = CA-324/CA-325 = Las Flores Pipeline System = Santa Ynez
Pipeline System) lists them all in `OtherEnglishNames`, semicolon-separated
(`gem_schema.md`).

**A candidate that is probably part of, or another name for, an existing row is never a new row** (Baird 2026-10-14). Stage it as an `OtherEnglishNames` fill on the matched row (existing text kept, new name appended) and say in the note that there is a chance it is a different pipeline. **Every `OtherEnglishNames` suggestion names the page(s) where the name was found** (Baird 2026-10-14): the URL, read in full, in the note and in the chat message that proposes it. No page that uses the name means no firm suggestion; say so. After a merge, `python scripts/convert_matched_to_alias.py --apply` does this for every `matched_existing` record (alias map inside the script; originals are kept under `converted_to_alias` in `staged_new.json`). Non-English names go to `OtherLanguageAlternativePipelineNames`.

## Route / map research

For every new pipeline, a dedicated route search, in this order:

1. **Official GIS / geometry first** — developer project sites (e.g.
   `westerngatewaypipeline.com/project-details`), regulator GIS portals (Texas RRC Public GIS
   Viewer, BOEM OCS pipeline data, PHMSA National Pipeline Mapping System), Oil and Gas
   Watch (`oilandgaswatch.org`, digitized interactive routes), ArcGIS Online public datasets.
2. **No GIS file → visual route maps** — company press releases and investor presentations
   (schematic maps), trade-press articles (Offshore Magazine, OGJ, Pipeline & Gas Journal
   embed company maps), EIS/DEIS documents (detailed route maps, often PDF appendices),
   Federal Register notices with map references.
3. **Offshore / deepwater** — BOEM pipeline data (`data.boem.gov`), BSEE pipeline permits,
   Offshore Magazine's annual Gulf of Mexico map, the Enbridge interactive map
   (`enbridge.com/map`) for GoM assets; known platform/block coordinates (e.g. Green Canyon
   19 ≈ 27.88°N, 89.17°W) give low-accuracy endpoints.
4. **Conversions of existing pipelines** (e.g. Double H → Hiland Express): the existing route is already in PHMSA or company databases and GEM may already hold the geometry; say "conversion" in `RouteNotes`. Whether the conversion gets its own row, and how `PreviousFuel`, `ConversionYear`, and `Conversion [ref]` are filled, is in `docs/liquids/README.md` → "Converted pipelines" (applies to gas rows too).
5. **Assign `RouteAccuracy`** on the ladder in `docs/reference/route_conventions.md`
   (`high` traced/shapefile, `medium` digitized from a map, `low` A-to-B endpoints,
   `no route`; `high`/`very high` only for built pipe) and fill `RouteType`, `RouteNotes`
   (map source, endpoint coordinates, link to the visual map) and `Route [ref]` (the best
   map source URL).

## Escalate
If discovery surfaces more than ~5 candidate clusters in one country (a systematic
gap), pause and discuss scope before generating many new records.
