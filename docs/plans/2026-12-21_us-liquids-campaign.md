# US liquids campaign: crude slices, crude discovery, refined products (2026-12-21)

Baird asked on 2026-12-21 to finish the crude slices, run a crude discovery pass, then run a refined-products deep sweep and discovery pass. NGL comes after all three. Why: the modeling group at the National Laboratory of the Rockies asked for crude and non-HVL refined products only (`docs/liquids/README.md`).

Each batch is its own run dir and its own session (`docs/sops/lean_pass.md`: one batch per session). Pull a fresh snapshot at the start of each session and re-derive its row list; the slice assignment below is a starting point, not a frozen list.

## Order and scope

| # | Batch | Run dir (under `batches/united-states-oil/staging/`) | Rows |
|---|---|---|---|
| 1 | GC2 crude: Louisiana, offshore Gulf, Texas-to-Louisiana, Capline | `deepsweep-gc2-louisiana-gulf-crude-20261221/` | 36 |
| 2 | GC3 crude: Texas intrastate, New Mexico to Texas, SPOT, Seaway, Keystone links, Heidelberg (offshore) | `deepsweep-gc3-texas-crude-<date>/` | about 64; split in two if the worklist owes more than about 500 units |
| 3 | GC4 crude: Oklahoma and Cushing, Kansas, Nebraska, Colorado to Oklahoma | `deepsweep-gc4-midcon-crude-<date>/` | about 30 |
| 4 | MW crude: Midwest and East (Enbridge Mainline, Alberta inflows, Illinois, Michigan, Ohio, Ozark) | `deepsweep-mw-crude-<date>/` | about 53 |
| 5 | West crude: Rockies, Bakken, California, Alaska, Bridger systems | `deepsweep-west-crude-<date>/` | about 33 |
| 6 | Crude discovery (all regions, operating and in development, 25 km floor) | `discovery-crude-<date>/` | seeds from PHMSA operators and the Texas Railroad Commission layer |
| 7 | Refined products deep sweep (`oil products (only)`, `NGL, oil products`, `naphtha, oil products`) | `deepsweep-products-<date>/` | about 37 |
| 8 | Refined products discovery | `discovery-products-<date>/` | seeds as in 6 |

The starting assignment for 2 to 5 is `batches/united-states-oil/crude_slices_20261221.csv` (operating, construction and proposed `Fuel = oil` rows; cancelled and retired rows wait).

## Settings shared by every sweep batch

- Lean pass with status review; Sonnet research agents; `--owe-fill-cols` for Capacity, Diameter and the start and end location refs (state endpoints are what the model needs).
- Build the scope with `--exclude-pids @exclude_pids.txt`. `--include-pids` unions rows into the scope and does not restrict it.
- The liquids addendum is attached automatically for oil.

## Discovery seeds (batches 6 and 8)

- PHMSA 2024 annual reports: operators reporting crude or refined-products miles (`working_files/phmsa/`), matched against the owners and operators tab; an operator with many miles and no GEM row is a seed.
- Texas Railroad Commission layer 13: systems by operator with permit miles.
- Check the sizing note in `docs/liquids/README.md` before choosing a floor.

## Status

- 2026-12-21: plan written; batch 1 (GC2) dispatched as workflow run wf_30c52f87-cb9 (16 Sonnet agents, 36 rows, 323 owed units, 195 deferred).
- 2026-12-21: GC2 delivered, staged not applied, in the review app: 224 refs added, 79 fills (26 start or end states, 14 diameters, 8 capacities, 9 lengths), 17 open concerns (3 possible duplicates, 1 existence: P0085), 34 statuses confirmed, 2 unclear (P0085, P7394); about 69,000 subagent tokens per row; workbook `batches/united-states-oil/deliverables/pipelines_batch_20261221_2017_ET_united-states-oil-gc2_deepsweep.xlsx`, run notes in its `RUN.txt`. **Next session: GC3 Texas.**
- 2026-12-21: GC3 kept as one batch (64 rows, 559 owed units, 368 deferred) rather than split; dispatched as workflow run wf_1c4037fd-699, 27 Sonnet agents.
- 2026-12-21: GC3 delivered, staged not applied, in the review app: 351 refs added, 197 fills, 46 concerns (6 duplicates, 3 classification: P3834 Plantation is products, P5187 Texoma is gathering, P2623 Taft connector is NuStar's), 5 status changes (SPOT's three pipelines cancelled after the license surrender of 2026-12-11; P7990 Gray Oak expansion operating; P6527 Seahawk VEX lateral to construction); about 54,000 subagent tokens per row on claude-sonnet-5-6; workbook `batches/united-states-oil/deliverables/pipelines_batch_20261221_2144_ET_united-states-oil-gc3_deepsweep.xlsx`. **Next: GC4 Midcontinent and Cushing.**
- 2026-12-21: GC4 dispatched as workflow run wf_cc4d458f-3ee (14 Sonnet agents, 30 rows, 270 owed units, 156 deferred).
- 2026-12-21: GC4 delivered, staged not applied, in the review app: 158 refs added, 108 fills (Keystone Phase 3a filled, Jayhawk end moved to McPherson, Kansas, Keystone owner South Bow (USA) LP), 23 concerns (4 classification: one White Cliffs line went to NGL in 2019, row unknown; Redbud and Black Coyote are field gathering), 1 unclear status (P5395 Flanagan South Expansion); about 64,000 subagent tokens per row; workbook `batches/united-states-oil/deliverables/pipelines_batch_20261221_2236_ET_united-states-oil-gc4_deepsweep.xlsx`. **Next: Midwest and East crude.**
- 2026-12-22: Midwest and East dispatched as workflow run wf_9720c65a-63e (19 Sonnet agents, 53 rows, 500 owed units, 262 deferred). The agents got a shortened brief that points to the full BRIEF.md in the run folder.
- 2026-12-22: Midwest and East delivered, staged not applied, in the review app: 315 refs added, 177 fills, 31 concerns (8 duplicates: P2513 and P5483 are one Marathon line; P0031 and P2618 are both Enbridge Line 63 from Flanagan to Patoka; P2094 double-counts the two Alberta Clipper pump expansions; P2583 is an Express project, not Platte; 4 classification: Cochin and Southern Lights carry condensate, Laurel carries products, Spring Creek is gathering), 2 status changes (P0063 Double H retired after its NGL conversion, P7992; P2638 Joliet idled since 2020); 14 Enbridge Energy LP owner spellings to decide by hand; about 48,000 subagent tokens per row; workbook `batches/united-states-oil/deliverables/pipelines_batch_20261222_1323_ET_united-states-oil-mw_deepsweep.xlsx`. Fixed check_shard_coverage.py to judge Fuel on oil batches against the oil tab's words. **Next: West, Rockies and Alaska.**
- 2026-12-22: West, Rockies and Alaska dispatched as workflow run wf_21fac6bf-683 (12 Sonnet agents, 33 rows; shortened brief pointing to BRIEF.md).
- 2026-12-22: West delivered, staged not applied: 139 refs added, 94 fills (TAPS length back to 800 mi; the four Bridger systems partly filled; Pacific Pipeline 50,000 bpd), 11 concerns (3 gathering systems, Powder River Basin overlaps Powder River Express), 1 status change (P1292 Pikka sales line operating since May 2026); about 47,000 subagent tokens per row; workbook `batches/united-states-oil/deliverables/pipelines_batch_20261222_1408_ET_united-states-oil-west_deepsweep.xlsx`. **All 260 active crude rows have now had a deep sweep (GC1 to West). Next: crude discovery.**
- 2026-12-22: crude discovery dispatched, `discovery-crude-20261222/`, workflow run `wf_adb07c86-438`: 63 seeds in 6 agents, 2 search strategies, 1 consolidator, all sonnet, `stopBeforeVet` on. Seeds and the script that builds the run are in `discovery-seeds-crude-20261222/`. Next: Baird picks the scope of the queue, then one vetting agent per chosen line.
- 2026-12-22: crude discovery search stage finished: 117 candidate lines queued, 18 matched to existing rows, all 63 leads accounted for, 167 web searches. Nothing vetted or staged as a new row. Candidates by group: `discovery-crude-20261222/discovery/queue_groups.csv`. Not covered: the pipeline tables of Plains, Enterprise, Genesis, Enbridge, ONEOK/Magellan and Tallgrass. Waiting on Baird for the vetting scope.
- 2026-12-23: Baird asked for all 117 crude candidates to be researched in detail, in chunks. Four chunks, built by `discovery-seeds-crude-20261222/build_vet_args.py` (`--status` lists what is missing): c1 28 lines that cross a border plus two planned ones, c2 32 Texas, New Mexico and Oklahoma, c3 34 Rockies, Midwest, California and Alaska, c4 23 Gulf Coast and offshore. c1 dispatched as workflow run `wf_d0323b0f-371` (sonnet, vet only).
- 2026-12-23: c1 vetted, 28 of 28: 25 new rows, 2 matched to existing rows (Maumee to P0097, Navigator Panhandle to P7368, low), 1 held (BP No. 1 Cushing to Whiting has no sourced length). 137 searches, about 132,000 subagent tokens per line. Not yet merged; the refs have not been re-opened by script. c2 dispatched as workflow run `wf_b93aa911-bf0`.
- 2026-12-23: c2 vetted, 32 of 32: 28 new rows, 2 matched to existing rows (TexStar Eagle Ford to P2656, Tule to Three Rivers to P6501), 2 held on a status question (Four Corners East and West, which fed the closed Gallup refinery). 133 searches. Not yet merged; the refs have not been re-opened by script. c3 dispatched as workflow run `wf_ed6284f9-261`.
- 2026-12-23: c3 vetted, 34 of 34: 32 new rows, 2 held (Belle Fourche to Guernsey has no sourced length; CountryMark Johnsonville to Enfield may be gathering). 192 searches. Not yet merged; the refs have not been re-opened by script. c4, the last chunk, dispatched as workflow run `wf_3a81458c-9da`.
- 2026-12-23: c4 vetted, 23 of 23: 19 new rows, 4 held (Bonito on a status question; Melvin to Tuscaloosa, Yellow Creek and Raceland to Anchorage have no sourced length). 124 searches. All 117 candidates are now vetted: 104 new rows, 4 matched, 9 held. Next: merge, link and duplicate checks, workbook.
- 2026-12-23: crude discovery delivered, staged not applied: 106 new rows, 13 on the monitor list, 4 other-name fills on existing rows (P0097, P7368, P2656, P6501); 0 dead links; workbook `batches/united-states-oil/deliverables/pipelines_batch_20261223_1258_ET_united-states-oil-crude_discovery.xlsx`. Status questions for Baird: Four Corners East, Four Corners West, Bonito. **Next: a follow-up crude search of the six operators' tables not yet read, then refined products.**

- 2026-12-23: Baird accepted all 109 new crude rows and 95 routes. Rows appended as P8394 to P8502, routes merged (`7a03e801`), sheet route columns written, sync audit clean, review page updated. Refined products started.

- 2026-12-23: refined products deep sweep and discovery delivered, staged not applied: 121 new rows, 13 on the monitor list, 119 route candidates (58 high, 7 medium, 41 low, 13 straight sketches). NGL is next.

- 2026-12-24: two more crude routes, P8463 and P8493, applied to the routes repository and the sheet from Sunoco's map files; sync audit clean. Baird approved the start of NGL: deep sweep of the existing rows, then discovery, then routes.
