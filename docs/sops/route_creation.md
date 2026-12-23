# SOP — Route creation (candidate geometry, §8)

Produce candidate route **geometry** — a routes-repo-valid `<ProjectID>.geojson` — for
a pipeline (single PID) or every weak-`RouteAccuracy` row in a country, by walking a
**source ladder** and staging the result for a human branch+PR against
`GOIT-GGIT-pipeline-routes`. The agent **never writes the routes repo or the live
sheet by default** — both happen only on explicit per-batch authorization from Baird
(the agent-apply path in "Review flow" below + `workflows.md` §8 step 6); **no
coordinate is ever fabricated** — every lon/lat exits a vector source, a fitted
georeference transform, or an independently sourced endpoint.

This is distinct from the Country Sweep `routes` leg, which it *consumes*: that leg
suggests **corridor + endpoints prose** (`__ROUTE__` / `ROUTE_SUGGESTED` /
`ROUTE_PARTIAL`); this workflow turns endpoints/corridors into actual drawn geometry
(`ROUTE_CANDIDATE`). A prior sweep suggestion for the PID donates its sourced
endpoints to the endpoints/traced rungs.

## Inputs

- A fresh tracker snapshot (`header=2`) — never work from stale CSVs.
- Scope: `--country <C>` (all weak-`RouteAccuracy` rows) or `--pids P####[,…]`.
- The routes-repo mirror (`../GOIT-GGIT-pipeline-routes`) for the format validator +
  existing-route collision check.
- `data/boundaries/ne_50m_admin_0_countries.shp` (Natural Earth) for the integrity leg.
- The facility gazetteer (GOGET/GOGPT snapshots in `data/`) — endpoint anchors only.
- Optional: GulfPub recon sidecars (`batches/*/staging/recon-*/`) for the rung-1 shortcut.

## The source ladder (the heart)

Try rungs top-down per PID; take the highest rung that yields validated geometry. The
rung sets the **`RouteAccuracy` cap** — never suggest an accuracy the method can't earn.

| Rung | Method (`--method`) | Geometry from | RouteAccuracy cap |
|---|---|---|---|
| 1 | `sidecar` | GulfPub recon `geometry_sidecar.json` (keyed `gulfpub:<cmdty>:<OID>`, matched via that run's `match_diff.json`) | `high` |
| 2 | `gis` / `osm` | ArcGIS-REST FeatureServer/MapServer (`fetch_arcgis.py`) or OSM Overpass (`fetch_overpass.py`) | `high` |
| 3 | `traced` | agent digitization of a published map — GCP-fitted transform of hand-traced pixel polylines (`georef.py`) | `medium` |
| 4 | `endpoints` | great-circle densified line between two **sourced** endpoints | `low` |
| — | (fall back) | if even endpoints can't both be coordinated → leave the sweep's corridor-only `ROUTE_PARTIAL` suggestion, no geometry | — |

**GCP rules (rung 3).** Pick ≥4 ground-control points that are independently
geocodable (labeled cities, junctions, coastline crossings) — the lon/lat comes from
**geocoding the named place, never read off the map image**. Every GCP carries a
`source_ref`. Trace the pipeline as **pixel** polylines only; lon/lat is produced by
the fitted transform, never hand-typed. `georef.py` reports RMSE + leave-one-out
residuals + a condition-number check that refuses collinear/clustered GCPs.

**Registration threshold:** `rmse ≤ max(5 km, 2% of pipeline length)`. Above it, the
transform is not trusted — emit whatever partial geometry is possible AND a
**digitization packet** `packets/<PID>/` (the map file, a README, `gcps.json`
suggestions, the verified refs, the endpoints) so the map can be finished by hand in
QGIS. Registration failure is productive, not a dead end.

**Which geometry sources may be used (Baird 2026-12-23): all of them.** Always check the Texas Railroad Commission layer for any line that touches Texas, plus any other geometry that can be found online: other state maps, federal layers, company maps, public ArcGIS layers, OpenStreetMap, oilandgasmaps, and any other web map that turns up. Scraping geometry from a public web map is encouraged. Licensing is not a review question, because the routes are processed here and never borrowed directly. Keep the source name, layer URL, OSM way ids and attribution in the feature properties, the License column and PROVENANCE.md, but do not ask about the license in a note or a card. Disconnected OSM ways stay separate `MultiLineString` parts — **gaps are never bridged**. Two limits remain: never get around a login or token, and hold back anything that looks like it was posted by mistake (a contractor's unverified working file, a copy of the restricted National Pipeline Mapping System) and tell Baird.

**Choosing between sources (replaces the 2026-11-05 OSM rule).** OSM is an ordinary route source. Use the most detailed source that matches the row on operator, end points, diameter and length, and say in PROVENANCE.md which others were compared. A line that fits on length alone is not a match.

**The EIA ArcGIS natural gas pipeline layer is a last resort (Baird 2026-11-06).** It is generalized (MEP: 21 points over 487 miles). Look first for OSM (under the rule above), then a map found online: company system or segment maps, FERC eLibrary GeoPDFs or resource report figures, state GIS shapefiles, or another scrapable web map, extracted or traced. Use the EIA layer only when none of those exists, and say in PROVENANCE.md what was searched first. It can still serve as a coarse cross-check (P0213 and P5926, 2026-11-06).

**Facility gazetteer (GOGET/GOGPT) — internal, never citable.** Resolves named
start/end facilities to coordinates (sourced endpoints for the great-circle rung),
supplies snap targets for traced/fetched endpoints, and notes the extraction area /
plant a corridor plausibly serves. These are **GEM databases**: they drive geometry
internally only — **never written to a `[ref]` cell, never counted toward the
2-independent-source corroboration tier** (standing rule 1). Each anchored endpoint
still needs its own independent public `[ref]`. Every gazetteer hit is flagged
`citable: false` and recorded in the candidate's `facility_anchors` block as
provenance/audit, not a citation.

## Sequence (per PID)

1. **Fresh pull**, then build the worklist:
   `build_route_worklist.py --csv … --country … --commodity … --staging …`
   — groups scope by ProjectID (routes-repo files are per-PID; a multi-segment network
   becomes one merged candidate), and gathers existing-route presence + geodesic km,
   prior `__ROUTE__` suggestions, GulfPub sidecar hits, and facility anchors.
2. **Agent map/portal research** (non-script, for rungs 2–3): find the best public GIS
   layer or published map. **Every URL through `scripts/url_verifier.py`** (even ones
   that worked before; GEM URLs rejected). New GIS endpoints get appended to
   `sources/gis_endpoints.yml` + a `source_roster.md` line.
3. **Fetch / trace** per the chosen rung: `fetch_arcgis.py` / `fetch_overpass.py` write
   to `fetched_layers/` (gitignored) with a `.meta.json` provenance sidecar; `georef.py`
   fits the transform and reports RMSE. Map-trace layers meant to be opened in
   QGIS must carry **flat scalar properties only** — a nested object or array
   becomes a `QVariantMap`/`QVariantList` and the OGR GeoJSON writer then
   refuses to write any feature traced off the layer ("Invalid variant type for
   field …", 0 of N features written). Split per-commodity values into one
   scalar per feature; `;`-join name lists.
4. **Assemble:** `build_route_candidate.py --pid … --method … <inputs>` normalizes the
   geometry (merge → linemerge → strip Z → 6 dp), optionally snaps an endpoint to an
   anchor (refused beyond `--snap-max-km`), writes `candidate_routes/<PID>.geojson`,
   runs the **validation gate**, computes replacement framing + `geometry_signals` vs
   any existing GEM route, and upserts a `ROUTE_CANDIDATE` record into `candidates.json`
   + `staged_resolutions.json`. Each candidate also stages **paste-ready APPEND values**
   for the sheet's route provenance columns (rendered as `Proposed RouteCreator` /
   `Proposed RouteNotes` / `Proposed Route [ref]` on the RouteCandidates tab — Baird
   2026-07-30): `RouteCreator` is set to `CB` (never appended), `RouteNotes` a per-method stamp ("CB: route
   from gulfpub" / "CB: route guessed from endpoints", override with `--routenote`),
   and `Route [ref]` every verified link that informed the route (`--route-ref`,
   repeatable, plus the endpoint refs) — current cell content is always preserved,
   never overwritten. `--accuracy` accepts the sheet's
   `very low (straight line/schematic)` for pure two-point endpoint lines (below the
   endpoints rung's `low` cap).
5. **Workbook + recalc:** `build_ref_workbook.py --staging … --output …` renders the
   `<Cmdty>_RouteCandidates` tab; then `recalc.py`.

**Stage FULL notes — never pre-truncate.** The `--notes` passed to
`build_route_candidate.py` become the sheet's RouteNotes verbatim at apply time;
routing-choice rationale and corroboration commentary must survive intact. The
China 2026-07-30 batch truncated notes at assembly (~635 chars, mid-sentence on
68/79 rows) and needed a follow-up 75-cell extension write
(`notes/sheet-write-2026-07-30-china-gas-routenotes-extension.csv`) rebuilt from
`research_results_merged.json`. Pass the complete corridor + researcher notes.

**A route for a new row that is not on the sheet yet (first case: Buckeye, 2026-12-19).** `build_route_candidate.py` needs a ProjectID, and a discovery candidate has none until it is appended. To put the route on the new-row card in the review app, stage the record with `project_id` set to the card's id (`new:<slug>`, the slug from `staged_new.json`) and name the file `candidate_routes/new-<slug>.geojson`, from a small script in the route-creation folder that reuses the builder's functions (`batches/united-states-oil/staging/route-creation-buckeye-20261219/build_routes.py`). The format check refuses that file name; record it as a warning, not a failure. When the row is appended, rename the file to `<ProjectID>.geojson` and set the record's `project_id` before any routes-repo step.

## The validation gate (`validate_route_candidate.py`)

Three legs, on every candidate before delivery. `errors` ⇒ FAIL (red QC cell, listed
not dropped); `warnings` are surfaced but pass.

- **format** — the routes repo's OWN `validate_geojson.validate_file` (imported
  read-only, vendored minimal fallback if the mirror is absent), so a candidate that
  passes here passes the repo's CI: filename `P####.geojson`, valid JSON, single
  Feature or FeatureCollection, WGS84.
- **integrity** — geodesic length vs summed segment `LengthKnownKm`/`LengthMergedKm`
  within `[0.75, 1.33]`; landfall countries ⊆ `CountriesOrAreas ∪ {start, end}`
  (Natural Earth, offshore-lenient); both endpoints inside start/end. **Method-aware:**
  an `endpoints_greatcircle` candidate can't know true routed length or transit
  countries, so length-ratio and unlisted-landfall become **warnings** there, not FAILs.
- **collision** — if GEM already has a route for the PID, the candidate must be flagged
  `replacement=true` (`--replace`); otherwise FAIL (never silently overwrite).

## Output

```
batches/<scope>/staging/route-creation[-<qualifier>]/   # e.g. batches/egypt-gas/staging/route-creation, batches/israel-gas/staging/route-creation-p3620-p3657
  worklist.json
  fetched_layers/                # raw fetched GIS layers + .meta.json (gitignored)
  candidate_routes/<PID>.geojson # THE deliverable — routes-repo-valid (committed)
  packets/<PID>/                 # digitization packets when RMSE fails (committed)
  candidates.json                # rich per-candidate metadata (workbook render input)
  staged_resolutions.json        # ROUTE_CANDIDATE records, meta.mode="route-creation"
```

Workbook: `batches/<scope>/deliverables/pipelines_batch_<stamp>_<scope>_route-creation.xlsx`
(`<stamp>` = `TZ=America/New_York date "+%Y%m%d_%H%M_ET"`; never overwrite).

## Standing rules (echoed)

- **Never write the routes repo or the live sheet without per-batch authorization** —
  candidate geometry is staged in THIS repo; by default the researcher opens the
  branch+PR, and the agent applies only when Baird explicitly authorizes that
  specific batch (see "Review flow" below).
- **Never fabricate coordinates** (rule 2): lon/lat only from a vector source, a fitted
  transform, or a sourced endpoint. Traces are pixels; GCPs carry `source_ref`; never
  hand-adjust output coordinates.
- **A route is never auto-replaced.** An existing GEM route → the candidate is framed as
  a replacement (yellow fill); a `high`/`very high` GEM route disagreeing badly is an
  escalation/**conflict**, never a replacement (mirrors `replacement_candidate()`).
- **GOGET/GOGPT drive geometry internally only** — never a `[ref]`, never a
  corroboration source.
- **Source attribution** (OSM way ids included) rides through end-to-end; there is no license question at review (Baird 2026-12-23).
- **Multi-segment PIDs → one merged file.** Never point a deep-sweep merge
  (`merge_deepsweep_shards.py`) at a route-creation staging dir — it drops `__ROUTE__`
  records on re-merge.

## Pre-delivery checks

Gate clean (or FAILs explicitly listed with red QC cells + a next step); every
candidate geojson passes the routes-repo `validate_geojson.py`; spot-open 2 candidates
in geojson.io / QGIS; optional dress-rehearsal with the routes-repo `qc_routes.py`
(REPORT mode) on `candidate_routes/`; README present; every endpoint `[ref]` verified
and GEM-free. Full checklist: `docs/sops/qc.md`.

## Escalation gates

Stop and report rather than mass-producing weak geometry if: **>30%** of a batch lands
on rung 3/4 (weak sourcing across the country); a replacement is proposed **against a `high`/`very high` GEM
route** (conflict, not replacement); or a whole class of length ratios looks
systematically off (likely a segment-vs-network granularity misread, not a finding).

## Review flow (Baird, after delivery)

**Default (human path):** open candidates in geojson.io / QGIS → branch on
`GOIT-GGIT-pipeline-routes` → run its `qc_routes.py --copy` → PR → then the
sheet-side `RouteType` / `RouteAccuracy` / `RouteNotes` / `Route [ref]` land via
a separate §5 Update batch.

**Review app.** Route candidates can be decided line by line in the review app
(`review_app/README.md`): accept = the candidate geometry is good to apply, hold / reject /
suggest as for any line. On an authorized §8 apply, `apply_route_candidates.py --decisions`
(instead of `--pids`) takes the PID list from the `route` lines a person accepted in the
`--staging` dir's `review_decisions.json`; both flags together, or no accepted route line, exits
before the plan. The plan / review / `--apply` protocol and the three-way sync below are
unchanged, and accepting in the app authorizes nothing by itself.

The review app also shows each candidate on a map, and a line whose geometry is already in the routes repo shows as already added (`review_app/route_state.py`), so it is not applied twice. `apply_route_candidates.py --apply` writes an `applied` marker (`{date, by, sheet_row, commit, backup}`) on each candidate it wrote in `staged_resolutions.json` and records an `apply` decision in the store `log` tab; `--decisions` skips a PID that is already added. `build_route_candidate.py` stamps a plain `provenance` summary (how the route was traced, from which map, with how many control points) on each new record, and the page shows it with the snapshot and overlay pictures from the run folder, so keep those files in the staging dir. Every §8 apply is followed in the same turn by a rebuild, publish and `--mark-published` of the review page.

### The three-way sync rule (cardinal — Baird 2026-07-31)

**`RouteType`, `RouteAccuracy`, and the routes repo must ALWAYS agree.** They are
one fact stated three ways, never three independent judgments:

| Routes repo | `RouteType` | `RouteAccuracy` |
|---|---|---|
| geojson with real coordinates | `Mapped route (at any accuracy)` | the earned tier — `very high (within meters)` … `very low (straight line/schematic)` |
| no geojson / empty placeholder, nonzero length | `Not mapped (but could be — route or endpoints are known)` (the default) | `no route` |
| no geojson, route exhaustively searched for and not found | `Unavailable (cannot find route)` | `no route` |

- **`Not mapped` is the default for any pipeline with nonzero length and no route (Baird 2026-10-20).** Use `Unavailable (cannot find route)` only after an exhaustive search for the route, and say what was searched in `RouteNotes`. Never set it by default on a new row.
- **A merged route ALWAYS flips `RouteType` to `Mapped route (at any accuracy)`.**
  "At any accuracy" is literal: `very low (straight line/schematic)` is still
  mapped. A low tier is never a reason to leave `RouteType` unmapped, and it never
  justifies leaving `Unavailable (cannot find route)` in place — the route was
  found, that's why there's a geojson.
- Setting `RouteAccuracy` away from `no route` **without** setting `RouteType` is
  a defect, not a partial apply. The two columns move together or not at all.
- Conversely, never set `RouteType = Mapped` for a PID whose geometry did not
  merge (QC-excluded, still a corridor partial). Excluded from one half means
  excluded from both.
- `apply_route_candidates.py` enforces this: it writes `RouteType` in the same
  batch as `RouteAccuracy`, and gates every row on a non-empty geojson actually
  being present in `../GOIT-GGIT-pipeline-routes`.
- Rows applied before this was enforced are repaired with
  `--backfill-route-type --pids <list>` (writes only the `RouteType` cell, same
  plan → review → `--apply` protocol). Applies to China gas 2026-07-30 (79 rows).

**Authorized agent apply (per-batch only; the CLAUDE.md sheet-write carve-out):**
when Baird explicitly authorizes it for a specific batch, the agent runs both
halves itself — routes repo first (qc_routes gate REPORT → `--copy`, WARNs need
an explicit `--include`, positional targets before flags; branch → commit →
`merge --no-ff` → push), then the sheet columns via
`scripts/apply_route_candidates.py` (plan phase → Baird reviews the plan +
backup CSV → `--apply` with readback verification). Appends never overwrite:
RouteNotes gets the CB stamp + " — " + researcher notes, RouteCreator is SET to
`CB`, never appended to the prior initials (Baird 2026-10-15; gas tab only — the oil tab has no RouteCreator column), Route [ref]
gains only URLs not already present; `RouteAccuracy` must currently be
`no route` and `RouteType` is set to `Mapped route (at any accuracy)` in the
same write (see the three-way sync rule above). Authorization never carries to
the next batch. **The two halves are one unit (cardinal rule, Baird 2026-07-30):
the routes repo must stay in sync with the backend sheet — never merge routes
without applying the matching sheet columns in the same batch; a QC-excluded PID
drops out of both halves.**
Recipe: `docs/workflows.md` §8 step 6; first use Egypt gas 2026-07-30.

## Iterate

Expect Baird to challenge specific candidates. Acknowledge, re-source, regenerate —
**do not defend** wrong geometry (standing rule 3).
