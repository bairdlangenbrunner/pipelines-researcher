# Liquids (oil and NGL) research guide

Gas rules and sources in the rest of this repo do not carry over to crude, NGL and refined-products pipelines. Read this alongside the SOPs for any GOIT batch. Source entries below are leads until the US liquids pilot confirms each one loads, names pipelines and states values; then they move to `docs/reference/source_roster.md`.

## Why the US oil and NGL update exists (2026-12-11)

A meeting with an energy-systems modeling group (open-source model, in the family of the power-sector REEDS model) asked for capacitated state-to-state pipeline values for crude and refined liquids. That sets the priorities: capacity, start and end states, diameter, pressure, status of in-development lines and capacity expansions, then routes. Barge and rail routes and refinery capacity are outside the tracker. EIA's refinery capacity tables are public.

## Which countries are done (2026-12-27)

The `Research coverage` tab of the backend sheet records which countries have had a comprehensive research pass, per fuel, with separate manual and AI-assisted columns (`done`, `in progress`, or blank for not recorded). Refined products and petrochemicals have been researched only in the United States so far. Update it with `scripts/research_coverage.py` when a pass starts and when it finishes, without asking (rule in `CLAUDE.md`).

## Owner parents and IDs (2026-12-28)

The `Parent` and `OwnerEntityIDs` columns on the liquids tab read a snapshot we build from the GEM database. Rebuild it after adding rows or changing owners: `ownership_handoff.md` in this folder.

## Terminology that differs from gas

- Capacity is quoted in bpd or Mb/d (NGL also as Y-grade or by purity product), and depends on pump stations, drag reducer, product and batch mix. Record "nameplate", "current" and "after expansion" as stated, never as one number.
- Expansions come as open seasons, reversals, conversions, pump station additions and looping. Gas says loops, uprates and compressors.
- FERC regulates oil and NGL lines through tariffs and annual Form 6 reports, not certificate dockets. Texas Railroad Commission T-4 permits and other state commissions matter.
- Pressure means maximum operating pressure. Keep the source's own units (psig, psi, MPa, bar).
- Refined products lines (gasoline, diesel, jet) are `oil products` in `Fuel`. CO2 and naphtha-only lines are out of the US update.

## Converted pipelines (2026-12-27)

- **The line already changed product and stayed on the liquids tab** (crude to refined products, crude to NGL): keep one row. `Fuel` is what it carries now, `PreviousFuel` what it carried before, `ConversionYear` the year service with the new product started, and `Conversion [ref]` the source. Capacity, name, status, and dates describe the line today; the old capacity goes in the notes and the old name in `OtherEnglishNames`.
- **The conversion crossed between gas and liquids:** a row in each tracker. The old row is retired in the conversion year, the new row carries `PreviousFuel` and `ConversionYear`, and the notes on each name the other.
- **The conversion is planned, was cancelled, or covers only part of the line:** a row of its own, and the existing row keeps describing what is in service. The new columns stay blank until the conversion happens.
- **A new line built partly from converted pipe** gets the columns only when at least half its length was converted. Otherwise the reused part goes in the notes.
- **More than one conversion:** `; ` lists, oldest first, paired by position (`oil; NGL` with `2013; 2018`), `unknown` for an undated one. A reversal, an expansion, or a change of grade is not a conversion.

## Source leads to verify in the pilot

- PHMSA hazardous-liquid annual data (mileage by commodity and install decade; local operator list in `data/`)
- FERC liquids tariffs and Form 6 filings (eLibrary); public documents only
- Texas Railroad Commission pipeline layer and other state commission records
- EIA petroleum tables (refinery capacity, crude movements by pipeline)
- Oil and Gas Watch (`oilandgaswatch.org`, read through its data API)
- Operator system pages and investor decks (Plains, Enterprise, MPLX, Energy Transfer, Targa and others)
- Trade press: Oil & Gas Journal and similar, for open seasons and expansion announcements

The EIA gas pipeline projects workbook rule in `CLAUDE.md` is gas-only. Do not apply it to oil.

## Wiring (2026-12-11)

- `docs/liquids/brief_addendum.md` is appended to every agent brief when the commodity is oil. `build_deepsweep_args.py` and `build_discovery_context.py` put it in the args as `addendum`, and `critical-deep-sweep.js` and `country-discovery.js` append it to each contract. Edit the addendum, not the workflows.
- `build_ref_worklist.py` still owes `Pressure` on oil rows by default, on purpose: the update wants it, and `UNRESOLVED` with a note of what was searched is a valid outcome. Lean passes defer it like any other blank fill.

## Source checks (2026-12-11)

- EIA refinery capacity and crude-movements-by-pipeline pages load. They are context for plausibility, not per-pipeline refs.
- PHMSA hazardous-liquid annual data (local zip in `working_files/phmsa/`) is operator-level: miles by commodity, state, diameter and install decade. No pipeline names, so it cannot ref one pipeline's capacity, diameter or pressure. Use it to sanity-check state and operator totals.
- Oil and Gas Watch pages read through `url_verifier` (200 on a real ref).
- Texas RRC: layer 14 is gas only. Crude, NGL ("Highly Volatile Liquid"), refined products and CO2 are on layer 13 ("Pipelines"), service path `rrc_public/RRC_Public_Viewer_Srvs`. Query `where=SUBSYSTEM_NAME='<name>'` with `f=geojson&outSR=4326`, no auth, 1000 records per call. It gives operator, commodity, system and subsystem, diameter, T-4 permit, permit miles, interstate flag, status and county. It has no pressure or capacity (pilot 2026-12-11).
- **The Texas RRC map counts as a source for length and status (Baird 2026-12-25)** where the record itself makes the product clear, by its operator, system or subsystem name. The layer has no ethylene, propylene or butadiene value, so a line whose names do not say the product stays a lead. Cite the query URL for that permit or subsystem. The length is the Texas part only.
- FERC oil pages: the guessed URLs 404. Find the Form 6 and tariff pages through FERC eLibrary or a search before citing; page 700 reports barrels and barrel-miles, an indirect throughput check and never a capacity.

## Pilot results (2026-12-11, Permian Express and Delaware Express)

- Productive: SEC filings (EDGAR full-text search `efts.sec.gov/LATEST/search-index`, read with `fetch.py --text`), the EIA pipeline projects workbook through a Wayback raw copy, FERC order PDFs, the RRC layer, Wayback copies of operator pages and press releases, company releases.
- Pressure was not found for any of the six rows in tariffs, 10-Ks, EIA, FERC orders or the RRC layer. Expect `Pressure` to stay mostly blank; untried leads are T-4 and P-5 filings, PHMSA consent agreements and operator fact sheets.
- Operator capacity statements are often system totals (Medallion 200,000 bpd covers the whole Delaware crude system, not the 61-mile mainline). Check the scope of every capacity figure.
- Paywalled or bot-walled: RBN, PGJ and TankTerminals shells, marketscreener decks.

## Open items

- **Petrochemical lines are in scope (Baird 2026-12-24):** ethylene, propylene and similar pipelines belong in the tracker, so Baymark (P3831, ethylene) stays. The NGL discovery run of 2026-12-24 skipped lines such as Westlake's Mont Belvieu to Longview ethylene pipeline as out of scope; a petrochemicals pass the same day added 61 rows (P8624–P8742 also holds the NGL rows). Their `Fuel` names the product, such as `petrochemicals - ethylene`, and `Grade` holds the propylene or butadiene grade when a source states it (Baird 2026-12-25; values in `docs/reference/controlled_vocab.md`).
- **NGL (2026-12-24, staged not applied):** three sweeps of the existing US rows (`deepsweep-ngl1-texas-permian`, `deepsweep-ngl2-midcon-rockies`, `deepsweep-ngl3-gulf-east`), 58 new rows in `discovery-ngl-20261224/`, and a route for each in `route-creation-ngl-20261224/`, all under `batches/united-states-oil/staging/`.
- **Follow-up email owed to the modeling group (reminder set 2026-12-18).** The group is at the National Laboratory of the Rockies (formerly NREL), building the FINITO model; their ask (crude and non-HVL refined products, so NGL comes last; state-to-state capacities; expansion cost functions) is in the Gmail thread "Introduction - Austin Puckett & Shane Weisberg". Baird asked to be reminded to draft a short note on what is being worked on and when to expect it. Draft only when Baird asks, as a Gmail draft for Baird to send.
- **Order (Baird 2026-12-18): crude (`Fuel = oil`) first, everything else later.** Refined products (about 28 rows: products only, NGL plus products, naphtha plus products), the 100 NGL rows, condensate and mixed `oil, NGL` rows are deferred, not dropped; NGL gets its own slice and brief once crude is done. CO2 stays out. Next crude slices, operating and in development only (cancelled and retired rows wait): GC2, 32 Louisiana, offshore Gulf and eastern Gulf rows; GC3, about 56 Texas rows; GC4, about 23 rows into Oklahoma (Cushing). Then the Midwest and the rest. Pull a fresh snapshot and re-derive each list at the start of its batch, one batch per session.
- **Slices.** Crude and refined products only, about 341 US rows; Gulf Coast states 175 (145 operating or in development), Midwest 115, Rockies 38, West 23, East 8. Slice 1 (2026-12-18): 46 Permian and Gulf Coast crude rows from Plains, Energy Transfer, Enterprise and Seaway, `batches/united-states-oil/staging/deepsweep-gc1-permian-crude-20261218/`, lean pass owing Capacity and Diameter fills. Delivered the same day, staged not applied: 311 refs added, 69 fill records, 21 open concerns (6 possible duplicates), 46 status reviews (44 confirmed, Avalon P2645/P2646 unclear), about 61,000 subagent tokens per row; workbook `batches/united-states-oil/deliverables/pipelines_batch_20261218_1245_ET_united-states-oil-gc1_deepsweep.xlsx`, also in the review app. 10-Ks from Enterprise, Energy Transfer and Plains carried most refs; the Railroad Commission layer filled Texas diameters.
- **GC2 (2026-12-21, staged not applied):** 36 Louisiana, offshore Gulf and Texas-to-Louisiana crude rows, `batches/united-states-oil/staging/deepsweep-gc2-louisiana-gulf-crude-20261221/`; results and the remaining batch order in `docs/plans/2026-12-21_us-liquids-campaign.md`. Shell Midstream Partners and Genesis Energy 10-Ks carried most refs; offshore starts use `Gulf of Mexico` as the state only when a source names the platform or block.
- **Buckeye discovery (2026-12-18, staged not applied):** 8 refined-products rows from Buckeye's public asset map (six Buckeye Products Pipeline segments, West Shore, Wood River), `batches/united-states-oil/staging/discovery-buckeye-20261218/`; lengths follow Buckeye's 2018 10-K groupings; capacity found only for Wood River. The map is an ArcGIS service (`gis.buckeye.com/hosting/rest/services/Hosted/PublicWebsiteData_PublicView/FeatureServer`, layer 2 = pipelines); the saved geometry in `source_geometry/` fed the route step: eight route candidates staged 2026-12-19 in `batches/united-states-oil/staging/route-creation-buckeye-20261219/` (accuracy medium, keyed to the new-row cards because the rows have no ProjectID yet; Wood River fails the length check, map line about 744 miles against the staged 1,000; the northeast network split between its two rows is explained in that folder's `PROVENANCE.md`). The map's "BDL" lines are third-party pipelines Buckeye Development & Logistics only operates, so they were not added.
- Pilot on the two staged batches (Permian Express, Delaware Express) to see what capacity, diameter and pressure the operator pages, tariffs and trade press give.
- **Coverage against PHMSA (2026-12-21, 2024 annual reports, onshore plus offshore miles):** crude 83,200 miles, 280 operators; refined products (non-HVL) 64,200 miles, 180 operators; HVL (NGL, LPG, ethane, ammonia, petrochemicals) 75,700 miles, 174 operators; CO2 5,300; dedicated ethanol 22. GEM's operating US rows carry about 46,000 to 59,000 crude miles, 24,000 to 31,000 products miles and 28,000 to 36,000 NGL miles (lower figure US-only rows). Refined products is the largest relative gap and is part of the modeling group's ask; fuel oils fall inside it (`oil products`), not a new category. No crude discovery pass has run yet; Buckeye was products only.
- **Capacity is never estimated (Baird 2026-12-28).** A capacity goes in the backend only when a source states it. Never work one out from diameter, pressure, length, throughput or a sibling line, not even as `inferred`. If nothing states it, leave it blank and say what was searched. Splitting lines or capacities by state is the modeling group's job, not ours.
