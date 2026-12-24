# United States

Crude + NGL (GOIT) and a very large gas network (GGIT). Richest regulatory data of
any country — use it for both attributes and routes.

## Regulators / official data
- **FERC** eLibrary (`elibrary.ferc.gov`) — interstate gas/LNG.
- **PHMSA** — safety + the National Pipeline Mapping System (`npms.phmsa.dot.gov`)
  for routes.
- **MARAD** — deepwater ports (export terminals).
- **BOEM** (`data.boem.gov`) / **BSEE** — offshore/OCS pipelines + permits.
- **Texas RRC** GIS viewer; **Alaska DNR** State Pipeline Coordinator.
- **EIA** Natural Gas Pipeline Projects workbook — project-level cost, miles, added capacity,
  diameter, in-service year, status, docket. **Every release since May 2018 is tracked** in
  `sources/eia_pipeline_projects/` (NOTES.md there: file-name quirks, citing a dated release,
  one-origin rule). `scripts/eia_crosswalk.py` pre-matches every US gas row to EIA projects and
  diffs the values; sweep prompts carry its per-PID block (from slice 2 onward — refresh the
  releases and re-run it at the start of each US gas batch). It pulls any new release first (`scripts/eia_release.py`). A value changes on EIA only when the newest release (August 2026 as of 2026-10-08) states a different one; a project that dropped off the newest release is flagged `DROPPED` as an existence question.

## Routing / GIS tips
- NPMS, Texas RRC, and BOEM give traceable routes (`high`/`medium`).
- Gulf of Mexico subsea lines: use OCS block coordinates for `low`-accuracy
  endpoints (e.g. Green Canyon 19 ≈ 27.88°N, 89.17°W). Offshore Magazine's annual
  GoM map and the Enbridge interactive map help.

## Gotchas
- **Deepwater crude export terminals** — four competing projects (SPOT, Texas
  GulfLink, Blue Marlin, Bluewater Texas): track MARAD license, EPA CAA permits, and
  FID *separately*; the pipeline component may have no new onshore pipe.
- **GoM deepwater 2024 FIDs** (Canyon Oil, Rome, Oceanus) — subsea, limited route
  data; low-accuracy routing from block coords.
- **Conversions** (e.g. Double H → Hiland Express): note as a conversion in
  `RouteNotes`; the existing route may already be in PHMSA/GEM.

## Gas (GGIT) — the staged campaign

US gas is **529 rows / 4,935 ref units**, ~12x the largest pass this repo has run, so it
is being worked in slices, not as one country sweep. Slice 1 = the **217 operating rows
last touched <=2023** ("stale operating cohort"), sub-sliced by region. **Slice 1 is fully
swept** (batch 1 Texas 45, batch 2 Gulf Coast 50, batch 3 Appalachian/Mid-Atlantic 46,
batch 4 West 46, batch 5 45). **Batch 5 (`deepsweep-remainder`, 45 rows) closed slice 1**: the 30-row
cohort remainder (scattered Midcontinent / Southeast / New England — "East" was a misnomer) plus,
by Baird's ruling 2026-09-10, **every US gas row with a blank `LastUpdated`** — 14 cancelled rows
and P2041 Taproot Baja / Rattlesnake Extension (operating; a segment of batch 4's P0386, and it
reads `Fuel = Oil` on the gas tab). It ran with `--status-review` so the 14 cancelled rows got
verdicts there, the first batch start-to-finish on the fixed rule-4(e) contract — delivered
2026-09-10 `_1526_ET`, **rebuilt 2026-09-15 `_1231_ET`** (the 09-10 file is in `archive/`), gates
E/F/I/I'/J/L 0, staged not applied. Headlines: four "cancelled"
rows were built (P0376, P0380, P2008 — re-scoped into Texas Eastern's TEAM projects — and P0317);
P0171 Constitution cancelled -> proposed on its 2025 revival; **P2649 and P4381 are one pipe**
(FERC CP15-504) on two rows; P2041 is crude/water gathering (resolved 2026-12-21: the whole Taproot Baja system, P0386 + P2041, now lives on the Oil/NGL tab only; the 2018 gas plan was never seen built; `notes/sheet-write-2026-12-21-taproot-move-to-oil.csv`; P2041's straight-line route ends near Idaho Springs and needs redrawing); ownership moved on PNGTS (BlackRock + MSIP, 2024-08), Black Bear (Enstor, 2025-11) and
Guardian/Midwestern (DT Midstream, 2024-12). P2588/P2631 end in Maine, not Quebec.
P3162 North Bakken Expansion is now `Status = N/A` (was blank) and is out of scope.
**Slice 2 = 296 rows, never swept** (recounted 2026-09-10 against batches 1-5): 108 operating
(LastUpdated 2024-25), 97 proposed, 52 cancelled, 26 construction, 11 shelved, 2 idle —
**confirmed at scoping 2026-09-10 against the fresh snapshot: 4,520 units** (`--owe-fills`:
HAS_REF 1,832 / MISSING_REF 1,060 / MISSING_VALUE 1,628; 592 of them operator/owner). Its
citation base is ~63% (HAS_REF over ref-bearing units), so re-verifying existing refs is a large
share of the work. State audit + batch plan: `staging/state-audit-20260910/`
(`slice2_state_audit.csv`, `slice2_duplicate_candidates.csv`); 19 no-route blank-state rows carry
a name-based `region_src = name (provisional)`.
State-column typos outside slice 1, for slice 2's audit: `Kentuky`, `Tennesse`, `North Carolna`,
`North Caolina`, `West Virgina` (end). Batch 5's own: P2495 `Inidiana` (sourced to Indiana,
Lake County — not Illinois), P1997 `Masschusetts`, P0380 `Teaxs` — carried as `Location [ref]` fills on its shards.

**Order of work — Baird's ruling 2026-09-10, this is the campaign plan.**
1. **Gas batch 5** (cohort remainder 30 + blank-LastUpdated 15 = 45 rows / 666 units) — DONE
   2026-09-10, rebuilt 2026-09-15 (`_1231_ET`, staged not applied); slice 1 closed.
2. **Gas slice 2** (296 rows) — scoped 2026-09-10. **Baird chose Option A: deep sweep ALL 296
   with `--status-review` on**, in 7 batches `staging/deepsweep-s2-*` (the `planA` column of
   `state-audit-20260910/slice2_state_audit.csv`). This absorbs step 3. Batches A1-A7 =
   `gulf-indev`, `gulf-se-operating`, `tx-indev`, `tx-midcon-operating`, `appalachian-indev`,
   `northeast-alaska`, `west`; each dir's `BRIEF.md` carries its route-first cases, duplicate
   families and status leads (passed as `extra_brief`).
   **Progress: ALL SEVEN BATCHES DELIVERED, slice 2 research closed 2026-09-15** (staged not
   applied — seven workbooks to work). A5 `appalachian-indev` `_0656_ET`; A1 `gulf-indev`,
   A2 `gulf-se-operating`, A3 `tx-indev` and A4 `tx-midcon-operating` all rebuilt together at
   `20260915_1116_ET`; A6 `northeast-alaska` and A7 `west` rebuilt at `20260915_1212_ET` after
   the fuel hold, with carried refs stamped `name_found`. Superseded and moved to `archive/`:
   A1 `_1712_ET`, A2 `_0952_ET`, A3 `_1022_ET`, A6 `_0629_ET`, A7 `_0648_ET`.
   **Current workbooks (2026-09-30):** all US gas workbooks were re-tiered `20260930_1455_ET`; six of the
   seven slice-2 batches (all but A7 `s2-west`) and slice-1 `west` + `appalachian` were rebuilt
   `20260930_1703_ET` after 20 gate-M narrative `contested`/`values` cells became bare candidates (original
   text kept in each record's `researcher_notes`, tagged `[gate M fix 2026-09-30]`). Older stamps are in
   `archive/`. Gate M is 0 on every US store.
   **Second-publisher pass (2026-09-30, Update run, all 49 not-green status changes worked):** the seven batches
   `remainder`, `s2-appalachian-indev`, `s2-gulf-indev`, `s2-gulf-se-operating`, `s2-tx-indev`,
   `s2-tx-midcon-operating` and `s2-west` were rebuilt `20260930_1815_ET` (they supersede the `_1455`/`_1703`/`_1733`
   builds; the older ones are in `archive/`). Lifted to green on a verified distinct second publisher: 19 of the 49
   (tx-indev 9; P2567 P2600 P2651 P3199 P3201 P2538 P2574 P3187 P0315 P2553). Contradicted or needing a ruling:
   P7853/P7854 (withdrawn, stay `construction`), P7851 (proposal corrected to `construction`), P2616 (year 2019, not
   2026), P0321 (FERC dismissed 2016, not 2017), P4448 (certificate was granted; Columbia Gulf), P7814 (REX's project,
   not Transco; `approved` is not a status), P7825 (`applied` is not a status; operator says construction), P0322.
   The rest found no second publisher and stay medium; each note lists what was searched.
   Every batch closes the required gates **E, F, I', J, L at 0**, is coverage-clean
   (0 unmergeable records, 0 silent UNRESOLVED) and recalc-clean; the advisory gates
   (A single-host, B/C/D/K, and gate I where a source supports the value without naming the
   segment) stay open by design — gate B's `__VALIDITY__` hits in particular are a repo
   convention artifact, not a defect.

   A1-A4 needed a repair pass first (2026-09-15): 41 finished records were silently
   unmergeable because `merge_qc.verified_refs` keeps a ref only when a verification is `ok`
   AND `contains_value` AND its URL is byte-identical to the staged `proposed_refs` entry —
   26 were missing `contains_value` outright, 8 had a URL mismatch or an unstaged ref, and 11
   were never actually supported (a contradicting figure, a system total standing in for a
   per-segment cell, or "adds zero pipe" inferred from a blank EIA cell) and are now
   `UNRESOLVED`-with-notes. Nine validity/status verdict-vocabulary variances were repaired at
   the same time. All seven `ADDENDUM.md` files are synced to one canonical version carrying
   those rules; the full account is in `notes/handoff-us-gas-slice2-20260914.md`.

   Open leads for the reviewer: A2 — P6584's operator is Kinetica Deepwater Express (not ANR)
   and OGJ suggests Delfin ownership; P7809 is in construction per EIA against an Aug-2025
   target, operator East Tennessee Natural Gas, spanning TN-VA-NC; P7106 Cumberland went
   proposed -> operating 2026-05-26; P0311's owner moves SCANA -> Enbridge Inc. A3 — P3969 is
   keyed `spec` but also carries an **existence** signal (no independent mention of a distinct
   "Texas LNG Lateral Extension" in any EIA vintage, FERC docket or Enbridge release). A1 —
   P7769 cites an opaque `storage.xata.sh` mirror for FERC order 183 FERC 61,049 because
   ferc.gov 403s; substitute the eLibrary accession, never fabricate one. Groups to adjudicate
   together at review (A6/A7): P7455/P7461/P7454, P7830, P7820/P7821, P7790/P7812, P3942,
   P7863, P2626, P0230, the slice-wide "Northwest Pipeline Co" -> "Northwest Pipeline LLC"
   rename, P3171, P7860, P7823, and P7109's possible identity with Targa's Bull Run Extension.
3. ~~In-dev / status-review leg~~ — **retired for US gas**: slice 2's deep + `--status-review`
   covers the 134 proposed/construction/shelved and 52 cancelled rows (the other 14 cancelled
   were reviewed in batch 5). Do not stage a second pass over the same cells.
4. **Discovery (§4)** — launched 2026-10-02, five regional slices run in parallel
   (`staging/discovery-<region>-20261002/`: `tx-permian`, `gulf`, `appalachian-se`, `midcon-north`,
   `west-ne-ak`). Baird's rulings 2026-10-02: **all history** (operating lines GEM never captured,
   any build year, plus in-dev and cancelled); **>= 25 km of new pipe**, shorter and compression-only
   projects to monitor; an expansion adding >= 25 km with no row of its own is a new row in the
   parent-system/SegmentName shape. Seeds = the 333 EIA projects >= 15.5 mi that the crosswalk matched
   to no GEM row (`staging/discovery-seeds-20261002/`: `build_seeds.py`, `build_slice_args.py`,
   `seeds_by_region.json`; 543 below-floor projects in `below_floor.csv`, not seeded). Aguirre LNG
   Pipeline (Puerto Rico, 42 mi) and Union Gas 2006 Expansion (Ontario) were left out as out of scope.
   **Delivered 2026-10-02: 219 new rows, 96 monitor, 31 matched to existing rows. The 219 new rows
   were APPENDED to the live sheet 2026-10-05 on Baird's authorization** (`scripts/append_new_rows.py`;
   P8091–P8099 took the nine buffer rows, P8100–P8309 were inserted as rows 4355–4564; one matching
   operators/owners row per ProjectID with Owner1/Owner [ref]; Researcher CB; backups
   `notes/sheet-write-2026-10-05-1959-append-new-rows-gas.csv` + the `-2003-…-diameter-text.csv` retype;
   plan + receipt in `archive/append-new-rows-20261005/`). The candidates carry `applied` in
   `staged_new.json` and no longer show in the review app or the discovery workbooks; the 96 monitor
   items and 31 OtherEnglishNames matches are still pending review. Owner stakes were written only where
   the staged owner stated one (16 rows); `Parent` has no cell and went into ResearcherNotes.
   One diameter is a range ("14-24", P8194) left as staged. Original counts:
   (tx-permian 41/17/3, gulf 36/18/7, appalachian-se 45/28/6, midcon-north 37/15/4, west-ne-ak
   60/18/11); every seed adjudicated; ~31.4M subagent tokens, ~20 min per slice. One workbook per
   slice, `deliverables/pipelines_batch_20261002_2053_ET_united-states-gas_discovery-<region>.xlsx`.
   Post-merge gate: `scripts/check_discovery_staged.py` (0 findings on all five after fixes). Agents
   wrote non-sheet keys (`StartState`, `StartYear`, `ProjectLevelCostCurrency`, `End [ref]`, refs keyed
   by the bare column name) that the workbook builder silently drops from the mirror; they were
   remapped to the sheet columns in staged JSON, so a re-merge of the shards would need the same
   remap. 23 owner names were restyled to the ownership team's spelling.
5. **Data center pipelines, no length floor (APPLIED 2026-10-16):** the 25 km floor above left out the short laterals that feed data centers. The second discovery pass ran as five regional slices plus three seed retries (`batches/united-states-gas/staging/discovery-datacenter-<region>[-retry]-20261016/`, `minKm: 0`): 14 new rows (13 with `DataCenter = yes`), 152 monitor items, 21 matched existing rows. The tag pass (`update-datacenter-tags-20261016/`, 217 rows) stages 10 `DataCenter = yes` fills; every row has an outcome in `meta.ledger`, including 51 `blank_noted` with the reason. Every `yes` carries a `DataCenterNotes` value on the related data center (column added 2026-10-16). Workbooks `…20261016_1821_ET…discovery-datacenter-*` and `…datacenter-tags` (the 1806 set is superseded); all in the review app. All accepted in the review app and written on Baird's authorization 2026-10-16: the 14 new rows plus P8323 (from the 10-02 Gulf discovery) were appended as P8311 to P8325 (`append_new_rows.py`, backup `notes/sheet-write-2026-10-16-1916-append-new-rows-gas.csv`), and the 10 tags were pushed with their refs and notes (P0234 in the 1831 push; P3885, P7800, P7806, P7810, P7860, P8093, P8096, P8234 and P8290 in the 1914 push). All 15 new rows have no route yet. The retries (2 to 6, through 2026-10-17) and the re-tag under the loosened ruling 1 (data centers named at all as a reason for the project, `update-datacenter-tags-loose-20261016/`) followed: 17 more `DataCenter = yes` tags were pushed 2026-10-17 (69 cells, backup `notes/sheet-write-2026-10-17-0828-review-app-push.csv`), and four more new rows were appended as P8326 to P8329 (Aquila, Bakken East Ellendale lateral, MVP Boost, We Energies Rochester lateral; backup `notes/sheet-write-2026-10-17-0828-append-new-rows-gas.csv`). Still open: about 128 monitor items (the watch list in `docs/research_backlog.md`, with an Asana reminder in gem-desk) and a route creation pass for all 239 routeless new rows P8091 to P8330, data center rows first (planned 2026-10-20: `docs/plans/2026-10-20_us-gas-new-rows-route-creation.md`, inventory in `batches/united-states-gas/staging/route-creation-newrows-20261020/`). P8318 (Hugh Brinson Abilene Laterals) got its route 2026-10-20 on Baird's authorization: the three Texas Railroad Commission lines under T-4 permit 10370 (ABILENE 24IN, 20 and 30, about 97 km together) were merged to the routes repo (`232e4869`) and the sheet route columns were applied at medium accuracy, with length left blank because the line-to-lateral match is unconfirmed (`batches/united-states-gas/staging/route-creation-p8318-20261020/`, backup `notes/sheet-write-2026-10-20-united-states-gas-p8318-route-columns.csv`). **Route creation for the new rows, 2026-10-23:** the accepted route candidates from `route-creation-newrows-20261020/` are all in the routes repo and on the sheet. The last two, P8092 (Glenn Highway proxy, very low accuracy) and P8315 (traced from a published map, medium accuracy), were merged to the routes repo (`5bc32371`) and applied to the sheet route columns the same day (backup `notes/sheet-write-2026-10-23-united-states-gas-newrows-route-columns.csv`). Status was also set to operating on P8094 (2004), P8120 (2006), P8177 (2007) and P8214 (2006), with refs from EIA's August 2026 release and company annual reports (backup `notes/sheet-write-2026-10-23-us-gas-new-rows-status.csv`). P8177's as-built length is unconfirmed. Rulings, the consistency line for `yes`, and steps: `docs/plans/2026-10-16_us-gas-datacenter-subfloor.md`.
6. **Then, maybe:** route creation (§8 — 85 gas rows are `Not mapped (but could be)` or
   `Unavailable`) and reconciliation.
   **Transco route pass, APPLIED 2026-11-06** on Baird's authorization (`batches/united-states-gas/staging/route-creation-transco-20261106/`, `PROVENANCE.md` there has the method): 11 routeless Transco rows got routes and 2 bad routes were replaced (P2574, P2600), merged to the routes repo (`77d5d304`) and applied to the sheet route columns (backups `notes/sheet-write-2026-11-06-united-states-gas-transco-route-columns.csv` and `…-transco-replacements-route-replacements.csv`). Most loop rows were cut out of the OpenStreetMap Transco mainline and Leidy Line at FERC mileposts and checked against the EIA pipeline map. Still open: P8289, P8282, P8278 and P8283 (no mileposts found), the 5-mile Dillon pipe on P4382, junk features in the P0271 route, P8285's start and end states (the loops run Mississippi to Georgia), and the OpenStreetMap license question.

**Oil was out of scope from 2026-09-10 until 2026-12-11, when Baird reopened it** for a US crude, NGL and refined-liquids update (capacity, diameter, pressure, state endpoints, in-development status, routes, discovery) for an energy-systems modeling group; plan and terminology in `docs/liquids/README.md`. The 448 GOIT US rows are scoped there. The two staged oil update batches (Delaware Express, Permian Express) get folded in and checked against the new pass. Pressure columns were added to the Oil/NGL tab 2026-12-11.

**US crude discovery (APPLIED 2026-12-23):** 109 new crude rows are on the live sheet as P8394 to P8502, and 95 of them have routes in the routes repo (merge `7a03e801`); the sheet route columns match. Fourteen rows have no route, and 13 candidates are still undecided on the monitor list. The six crude sweeps (GC1 to West) are staged, not applied. Stores: `batches/united-states-oil/staging/discovery-crude-20261222/` and `route-creation-crude-20261223/`. **Next: refined products**, first the existing rows, then discovery.

**US refined products (APPLIED 2026-12-24):** the high-confidence lines of the deep sweep of the 26 existing rows are on the live sheet, and 121 new rows were added as P8503 to P8623. 118 of the new rows have routes in the routes repo (merge `dc93d216`) and the sheet route columns match. Three have no route: P8519 Bromley-Cincinnati, P8567 Inland, and P8558 Frontera Juarez, whose staged line stops at the border and needs the Mexican side drawn. The routes for P8522 CALNEV and P8592 Philadelphia-Montello are much shorter than the recorded lengths and need a check. P8600 has no owner. 13 candidates are on the monitor list, and the medium and low lines are undecided. Stores: `batches/united-states-oil/staging/deepsweep-products-20261223/`, `discovery-products-20261223/`, `route-creation-products-20261223/`; what was found and what is missing is in each `RUN.txt` or `PROVENANCE.md`.

**US NGL sweeps (PARTIALLY APPLIED 2026-12-24):** the high-confidence lines of the three NGL deep sweeps (`deepsweep-ngl1-texas-permian-20261224/`, `deepsweep-ngl2-midcon-rockies-20261224/`, `deepsweep-ngl3-gulf-east-20261224/`) are on the live sheet; the medium and low lines are undecided.

**US liquids follow-ups (APPLIED 2026-12-24):** White Cliffs is two parallel lines and no source says which vintage carries which product, so by GEM's choice P2632 is the NGL line (90,000 bpd) and P0139 the crude line (100,000 bpd). P2688 and P2695 had each other's route files and were swapped; P0386 has a new medium-accuracy route (routes repo merge `18b52938`). P7271 is operating since 2023 on Phillips 66 filings alone. Still open: P3595's drawn route is about 1,078 miles against 390 on the sheet, P2695's route has a 135 km straight stretch although it is marked high accuracy, and the "Length estimates by pipeline" tab still holds the old lengths for P2688, P2695, and P0386.

**Buckeye refined-products rows, APPLIED 2026-12-19** from the review app accepts: 12 new Oil/NGL rows P8382-P8393 (Buckeye Products Pipeline segments, Laurel Altoona-Sinking Spring, West Shore, Wood River; `batches/united-states-oil/staging/discovery-buckeye-20261218/`), written into the tab's pre-made formula rows 2100-2111 (`append_new_rows.py` fills those in place on the oil tab, which has no ProjectID buffer rows). Eight of them got routes from Buckeye's public asset map at medium accuracy (routes repo merge `1f8aa26a`, sheet route columns through `apply_route_candidates.py`; `route-creation-buckeye-20261219/`). The Wood River route is 26% shorter than the staged 1,000 miles and was accepted as drawn.

**Reconciliation is dead for the US on GulfPub** — the extract holds 10 US gas features
and **0 US oil features**. There is nothing to diff. OSM is the opposite failure (62,221
US gas ways vs 529 rows); treat it as a route source for §8, not a recon input.

**The rule-4(e) recovery pass is COMPLETE (2026-09-09), and all four deliverables were rebuilt on
top of it** (`_1906_ET` stamps; every earlier US gas workbook is superseded and predates the
recovered refs). 70 subagents / 70 shards, 0 errors, into `ref_shards_recovery/` per slice
(tx 5, gulf 24, appalachian 27, west 14) — kept out of `ref_shards/` so a recovery shard cannot
clobber an original-leg one. **Gate L — uncited values never worked, the measure the pass
existed to close — went from 258 units of debt to zero on all four slices** (owed: tx 357,
gulf 422, appalachian 404, west 399), and gates E (orphan refs), F (banned/GEM) and J (blanks
coverage) are zero everywhere too. Coverage reports `0 with gaps` on all four.
Five defects in the merge/QC chain were fixed to get there, each now guarded: `merge_ref_shards.py`
appends an unseeded `MISSING_VALUE` unit as a `FILL` (the seeder never stages those, so recovery
research for them was being dropped at merge — the exact silent loss the pass existed to fix);
those records are tagged `leg: "refs"` so `merge_deepsweep_shards.py`'s FILL purge leaves them
alone; `check_shard_coverage.py` now blocks a sourced record whose `values` is empty (the ref-only
fold has nothing to compare, so the ref lands orphaned — appalachian P0310 shipped all 9 columns
that way and passed the old check); and the ref-less name columns (`OtherEnglishNames`, the
`OtherLanguage*` set) are exempted in both the coverage checker and gate E, since they have no
paired `[ref]` column at all.
Substantive findings the recovery surfaced: **P2497 Acadiana Expansion is documented throughout as
a Kinder Morgan Louisiana Pipeline LLC facility** (FERC CP19-484-000, KMI 8-Ks), not Tennessee Gas
Pipeline as tracked — a classification question, flagged not applied. P3585 North Bakken Operator =
WBI Energy Transmission, Inc.; P0239 Panhandle Eastern = Panhandle Eastern Pipe Line Company, LP;
P3170 Santa Fe Mainline construction began May 2020.
Still open from the pass: **21 contradictory duplicate `(ProjectID, ref_col)` records** where two
records on the same cell disagree (gulf P0192/P0263 Location, P2497 Start, P2500 SegmentCost,
P2594 Length, P5823 Diameter, P0165 Owner; appalachian P0153/P0182 Location; west P0151 FuelSource,
P0194/P0208/P0273 Location, P0231 Capacity+Length, P0273 Capacity+Length+Owner, P3158
Diameter+SegmentCost, P0281 Operator) — adjudicate before pasting those cells. A further 106
duplicates are complementary (one record refines the other) and 66 benign; the fold should absorb
those rather than let them accrete.

**Scope the slice by region, and audit the column you slice on first.**
`StartState/Province` is wrong on at least 2 of the 45 rows in batch 1 — P2613 Sierrita
(SheetRow 1349) reads `Texas` but the whole route is in **Arizona**; P2636 Wildcat
(SheetRow 1362) reads Texas->Texas but its origin traces to **Grady County, Oklahoma**
(flagged, not confirmed). Both were caught independently by two agents. A wrong state
does not just mis-describe a row, it silently pulls the wrong rows into the batch and
leaves the right ones out.

**The state columns were audited before batch 2** (2026-09-04,
`notes/audit-2026-09-04-us-gas-startstate-column.md`; data in
`batches/united-states-gas/staging/state-audit-20260904/`): every stale-operating row's
`Start/EndState/Province` was spatial-joined against its routes-repo geometry. **A sheet-vs-route
state mismatch is a research task on the pipeline, route FIRST (Baird 2026-09-10):** open the
geometry and judge whether it is an accurate trace of this pipeline (right corridor, right
termini, not the parent system or a sibling phase) against sourced maps/county lists; only then
decide whether the start/end cells or the route is wrong. A wrong route is a validity concern
(`contested: {"RouteAccuracy": ...}`, route-candidate recommendation for §8), never an edit to
the state cells to match it. Of the 172
non-Texas rows, 98 agree, 15 disagree (8 start / 7 end), 9 are blank on a routed row, and 50
have no route at all — 18 of those blank in the start column (14 FGT expansion phases,
P0251 Sea Robin, P2497, P2614, P5401). **Slice by the audit's `derived` state, never by
`--province`**, and cut the slice with `--country` + `--exclude-pids @<complement>`:
`--include-pids` is a UNION with the country scope, not a filter (Sweep SOP → carried rows).

**Recon legs are deliberately OFF for US gas.** GulfPub carries only 10 US gas features,
and OSM carries 62,221 US gas ways against 529 GEM rows — a 118:1 scope mismatch that
would bury the research legs in unmatched-reference triage. Revisit per-slice, never
whole-country.

**FERC silence is not an existence concern.** Many Texas gas lines are **intrastate** and
therefore never appear in FERC eLibrary. Check the **Texas RRC** (T-4/T-4A permits) before
treating a FERC gap as a signal — P0268's operator name was settled by an RRC permit.

- **Staged, NOT applied (gas):** batch 5, `batches/united-states-gas/staging/deepsweep-remainder/`
  (45 rows: cohort remainder 30 + the 15 blank-`LastUpdated` rows; deliverable
  `pipelines_batch_20260930_1455_ET_united-states-gas_deepsweep-remainder.xlsx` (re-tiered 2026-09-30)). 380 fills,
  136 validity records (83 concerns: spec 44, attribution 34, classification 3, duplicate 2),
  43 status reviews (10 change, 33 confirm); refs leg REFS_ADDED 279, UNRESOLVED 114.
  **Rebuilt 2026-09-15** after a post-delivery audit of the shards found defects the per-shard
  finish gate of the time did not look for; `ADDENDUM.md` in the staging dir is the full writeup.
  In short: 165 records cited the undated `EIA-NaturalGasPipelineProjects.xlsx` and were
  re-grounded onto `…Aug2026.xlsx` with a `[file / sheet / Excel row / project]` citation
  (watch the duplicate — EIA carries `Columbia to Eastover Pipeline` at BOTH row 833 and a
  stale row 838); 103 records overclaimed `tier`/`independent` against their own publisher
  count; 6 `UNRESOLVED` records staged refs they had not verified; 12 `contested` maps held
  prose where a pasteable candidate belongs; P0292's ref-less `ShelvedCancelledType` status
  change was re-keyed to the validity record that already carried it. `audit_shard.py` (added
  2026-09-14) now reports 0 findings across all 45 shards.
  No ref-gap/recovery leg was needed — coverage reported 0 gaps across all 45 shards. Two shards
  were hand-normalized before merge (originals in `rows_orig/`): P0186 wrote `refs:[{url,...}]`
  instead of `proposed_refs` + `verifications`, which the merge silently dropped (all 6 URLs
  re-verified with `--name KPC`); P2565's Location fill used `StartState`/`EndState`. P3295 stalled
  6x on the workflow's 180 s no-progress watchdog and was re-run as one agent with hard fetch
  timeouts.
- **Staged, NOT applied (gas):** batch 4, `batches/united-states-gas/staging/deepsweep-west-operating/`
  (46 operating West rows — the Rockies, Northern Plains, Pacific Northwest, Southwest and
  Upper Midwest remainder, sliced by the state audit's `derived` state; deliverable
  `pipelines_batch_20260930_1703_ET_united-states-gas_deepsweep-west.xlsx` (re-tiered 2026-09-30)). 861 records over
  the 663-unit worklist -> REFS_ADDED 276, UNRESOLVED 123 on the refs leg, 332 fills
  (293 folded to ref-only — the highest fold rate of the four slices), 130 validity findings
  (75 `concern` + 2 `needs correction` — spec 43, attribution 28, classification 4, duplicate 2).
  100 orange contested cells across 38 of the 46 rows on `Gas_Backend`, plus 51 across 23 rows on
  `Gas_OperatorsOwners`. `contested` arrived structured on 72 of 77 concerns; the other 5 name no
  backend column and stay row-level markers. Gate J's 3 owed blanks (P3170 Construction, P0239 and P3585 Operator) and gate L's
  36 never-worked uncited values were all closed by the recovery pass; both gates now read 0.
  Ran in two passes — 29 rows, then the 17 that died on a session limit; the resumed 17 added only
  1 new gap, so the split is not a quality seam.
  Headline findings: **P0266 Cheyenne–Beatrice should be `retired`, not operating** (the only
  status reclassification in the slice). **P0222's Owner2 Brookfield Infrastructure has fully
  exited** — remove it and move Owner3 to 62.50%. **P0246 and P0248 both move to Tallgrass
  Energy**; P0151 to Pembina (100%), P0207 to Berkshire Hathaway Energy, P0278 to DT Midstream,
  P3170 to Bernhard Capital, P2573 to Northwest Natural. P0231 Northern Natural: LengthKnown
  1,353 -> 1,377 mi and Capacity 2,900 -> 2,700 MMcf/d, both with a concrete corrected value.
  P0273 Transwestern LengthKnown 4,168.20 and Capacity 2,100 contested; P0316 LengthKnown 2.2 mi.
  P0194 Great Lakes runs **Manitoba -> Michigan**, not as recorded. P2517's SegmentCost 185M is
  contradicted by FERC's own 132,805,200 (Docket CP18-103-000) — flagged, not applied.
  **P2517, P2569 and P2615 are compression-only expansions**, so their blank Diameter is correct,
  not an omission (the agents documented the FERC facility description rather than leaving the
  cell silent). P0254's shard arrived in a schema the agent invented and was re-encoded onto the
  contract by `staging/deepsweep-west-operating/repair_P0254_shard.py` (research unchanged;
  pre-repair shard kept as `rows/P0254.json.preraw`).
- **Staged, NOT applied (gas):** batch 3, `batches/united-states-gas/staging/deepsweep-appalachian-operating/`
  (46 operating Appalachian Basin + Mid-Atlantic rows — OH/PA/WV/NY/MI/NJ/MD/DE/VA/IN, sliced by
  the state audit's `derived` state; deliverable
  `pipelines_batch_20260930_1703_ET_united-states-gas_deepsweep-appalachian.xlsx` (re-tiered 2026-09-30)). 861 records over
  the 663-unit worklist -> REFS_ADDED 384, REVERIFIED 6, DEAD_LINK 3, UNRESOLVED 318, 296 fills
  (248 folded to ref-only), 150 validity findings (83 `concern` — spec 45, attribution 33,
  classification 3, duplicate 2). 119 orange contested cells across 43 of the 46 rows on
  `Gas_Backend`, plus 43 on `Gas_OperatorsOwners`. **Gate J passes** — every owed blank was
  reported on, unlike batch 2. Citation base was the thinnest of the three slices (11 filled refs
  against 663 owed units, 1.7%), so the brief calibrated it as India/Ukraine: a blank means nobody
  looked.
  Headline findings: **P0176 `Dominion Gas Pipeline` and P3220 `Eastern Gas Transmission and
  Storage System` flag each other as duplicates** (both agents independently; adjudicate before
  editing either, and P3220 may belong as a SYSTEM/NETWORK row like P0169). P0176's
  `New United Kingdom` scar resolves to **New York** with a ref, and its Owner1 moves off Dominion
  Energy to Berkshire Hathaway Energy on the documented 2020 transaction. **Three Rover rows
  (P2438/P2604/P2635) carry a stale Owner2 = Blackstone; the 32.4% stake is Ares Management's.**
  P3202 Blue Water Compressor's `EndState/Province = Wisconsin` is wrong (Michigan — the station is
  entirely in-state). P2531 Empire North Expansion is compression-only -> `LengthKnown = 0`,
  Diameter blank. P0307 Mountaineer Phase I starts in **West Virginia**, not Virginia. P0221
  Diameter `29, 36` should read `24, 36`. P5830 REX Zone 3 East-to-West Capacity 1800 -> 1200 MMcf/d.
  P0169 Columbia Gas Transmission LengthKnown 19,312 -> 18,768 km.
  **P0182 Eastern Shore's 732 is stored in KM, not miles** (the batch brief's shorthand said miles —
  the agent caught the mismatch); it and Capacity 100 MMcf/d are both contested with no replacement
  value found, so they carry a row-level flag for human review, not a candidate.
- **US-only gas lengths in km, back to miles (2026-11-06, all 101 lines applied):** `batches/united-states-gas/staging/update-km-to-mi-20261106/`, 101 records over the 108 US-only gas rows whose `LengthKnownUnits` was km (rows that also list Canada or Mexico keep km and were left out, 14 rows). 89 high lines accepted as CB and PUSHED 2026-11-06 (247 cells, backup `notes/sheet-write-2026-11-06-1632-review-app-push.csv`); 10 medium lines decided by Baird and 9 pushed the same day (backup `notes/sheet-write-2026-11-06-1746-review-app-push.csv`; P0273 restaged to 2,590 mi from Energy Transfer's 2024 report, P0274 keeps the 1,400 mi mainline figure over the 2,190 mi system total; P0197 was written to 7,140 mi by another session). P0182 Eastern Shore is now staged at 517 mi. Not staged: P0176 (only a system-wide figure found), P0145 (no source found), P0173, P2607 and P6005 (km stands), P2516 and P8325 (zero length, no ref). P5830 and P5831 were folded into deep-sweep lines and their units pushed the same day (backup `notes/sheet-write-2026-11-06-1932-review-app-push.csv`). Follow-up `batches/united-states-gas/staging/update-p2607-p0145-20261106/` (staged, not applied): P2607 is NGPL's Sabine Pass Compression Project, not Transco's, so it moves to the NGPL system name and owner, with EIA's newest cost (65.9 million dollars); P0145 Access South owner goes from Enbridge Inc to Texas Eastern Transmission LP, and its uncited 1287 km is an open question, since FERC gives only 15.8 miles of loop shared by three projects.
- **Staged, NOT applied (gas):** batch 2, `batches/united-states-gas/staging/deepsweep-gulf-operating/`
  (50 operating Gulf Coast rows — LA/MS/AL/FL + offshore GoM; deliverable
  `pipelines_batch_20260930_1841_ET_united-states-gas_deepsweep-gulf.xlsx` (re-tiered 2026-09-30, rebuilt the same day with P4039 LengthKnown restaged as a value change 139.00 → 139.5 mi — SEC exhibit and FERC FEIS both state 139.5 — under the precise-value rule, Sweep SOP)). 926 records over
  the 715-unit worklist -> REFS_ADDED 244, REVERIFIED 9, DEAD_LINK 10, UNRESOLVED 184,
  326 fills, 153 validity findings (60 `concern` — spec 34, attribution 24, classification 1,
  duplicate 1). 90 orange contested cells across 39 of the 50 rows, concentrated in
  Capacity (9), LengthKnown (8) and SegmentCost (8). Researched in two runs: 13 rows
  2026-09-04, the other 37 on 09-08.
  The two owed blanks the original run skipped (gate J: P0192 `SegmentCost [ref]`,
  P2497 `Operator [ref]`) were both worked by the recovery pass; gate J now reads 0.
  17 of the 50 rows are Florida Gas Transmission, 14 of those expansion phases, so read
  segment-vs-system carefully: a system figure restated on a phase row is a `spec` concern,
  not a ref.
- **Staged, NOT applied (gas):** batch 1, `batches/united-states-gas/staging/deepsweep-tx-operating/`
  (45 operating TX-sliced rows; deliverable `pipelines_batch_20260930_1455_ET_united-states-gas_deepsweep-tx.xlsx` (re-tiered 2026-09-30) — the 09-04 builds are superseded: 1144 predates the contested-cell fix and 1354 predates the recovery pass).
  All 381 ref units carry an outcome -> REFS_ADDED 325, REVERIFIED 14, UNRESOLVED 42,
  595 proposed refs, 23 fills, 163 validity findings (74 `concern` verdicts; 90 records
  carry a `concern_type` — spec 65, attribution 23, classification 1, duplicate 1 — so
  16 sit on `confirmed (caveat)`). Three escalations ride in the workbook's
  README; the SegmentCost one has its own memo
  (`notes/escalation-2026-09-04-us-gas-segmentcost-unsupported.md`).
  Originally only 208 of the 381 units got a dedicated ref-research pass (`ref_researched`);
  the 173 that resolved off harvested validity-leg evidence were swept by the 2026-09-09
  recovery pass, which closed the slice's gate-L debt (357 owed) to zero.
- **P0271 Transco — Capacity is 7 years stale, candidate pinned (2026-09-04).** GEM's
  16800.00 MMcf/d is the year-end-2018 figure; the row's own cited ref (rextag) says 18.6
  Bcf/d, which is itself the 2021/2022 number. The FY2025 Williams/Transco joint Form 10-K
  (`sec.gov/Archives/edgar/data/99250/000010726326000006/wmb-20251231.htm`, filed 2026-02-24)
  states *"At December 31, 2025, Transco's system had a design capacity totaling approximately
  20.6 MMdth/d"* = **20,600 MMcf/d** (MMdth/d = MMcf/d for pipeline-quality gas), and its four
  itemised 2025 expansions sum to exactly the 19.8 -> 20.6 step. Tier **medium**, not high:
  no independent second source restates the system total (trade press traces to Williams' own
  April-2025 release; EIA's State-to-State workbook is independent but point-to-point, not a
  system figure). Staged as a CONTESTED candidate on `Gas_Backend`, not an applied edit —
  adjudicate before pasting, and repoint `Capacity [ref]` to the 10-K when you do.
- **State-column repairs pushed 2026-10-14** (`update-state-fixes-20261014`, 36 cells): `New United Kingdom` on P0259 is now Massachusetts (medium; P0176 was already New York), P0176 start Maryland, P2613 start Arizona, P0156 county names moved to the district cells with Pennsylvania in both state cells, and 21 abbreviation/typo cells spelled out. Not yet fixed, no loadable ref on the row to carry the change through `push.py` (P2502, P8216, P8267, P8268, P8290 — mechanical abbreviation/typo fixes) or not high confidence (offshore `Gulf of Mexico` rows, P0168, P0273, P2636, P0252, P0294, P3221, P0288, P2551).
- **LNG tags staged 2026-11-17, not applied** (`staging/update-lng-tags-20261117/`, in the review app). Two Gas tab columns were added the same day: `AssociatedLNG [ref]` (one ref for `AssociatedWithLNGExportOrImport` and `AssociatedLNGTerminal(s)`) and `AssociatedLNGNotes`. Rule (Baird 2026-11-17): `yes` on any sourced tie, direct feed or upstream feedgas supply, when the source ties this project to LNG export; the terminal is filled only when a source names it; import-only ties get the terminal with the flag blank; an expansion is tagged rather than the mainline it hangs off. All 772 US rows judged: 135 records (77 yes, 48 existing values confirmed with a ref, 10 import terminal only), 636 blank with a note. Open: P2247 Rosarito has `yes` in its terminal cell and no tie found (nothing staged, needs a person); P0262 TETCO Main Line is tagged on an Enbridge network statement (medium, a judgment call on the mainline rule); P1343 Shannon is in Ireland. **Pushed 2026-11-17:** the 66 high lines (281 cells, backup `notes/sheet-write-2026-11-17-1626-review-app-push.csv`); P0245 was accepted but skipped as stale, since someone corrected its terminal cell first. The 68 medium and low lines wait for a person. The flag column was renamed the same day from `AssociatedWithUSLNGExports` to `AssociatedWithLNGExports`, briefly `AssociatedWithLNGTerminal(s)`, and then `AssociatedWithLNGExportOrImport` (the terminal column from `AssociatedLNGTerminal` to `AssociatedLNGTerminal(s)`), on the Gas tab and in the Data dictionary, and its values changed from `yes` to `export` or `import` (every sheet `yes` became `export`, P3294 Point Comfort became `import`; staged import-only lines carry `import`, and P0157, P0328 and P0175 `export`).

## Open items
- Keep deepwater-export terminal pipeline components distinct from the terminal
  records (LengthKnown often 0 — onshore expansion only).
- **Staged, NOT applied (oil):** Delaware Express update batch (P7995 Targa NGL +
  P0354 Medallion→Plains Oryx — same name, NOT duplicates: different commodities/
  owners/vintages; researched 2026-06-12, `batches/united-states-oil/staging/update-delaware-express/`) and
  Permian Express I–IV batch (P0113/P2581/P2660/P2661 — Parent split 87.7/12.3,
  Operator = Sunoco Pipeline L.P., PE1 capacity 200k→150k bpd, PE2 StartLocation
  Wichita Falls→Midland, PE4 zeroed as expansion; researched 2026-06-11,
  `batches/united-states-oil/staging/update-permian-express/`).
