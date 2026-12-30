# Workflow recipes

Step-by-step command sequences for the workflows routed from `CLAUDE.md`. The SOPs
(`docs/sops/`) are the rules and the methodology, `docs/reference/` holds the rubrics
and conventions; this file is the glue — which commands, in which order. Read the
section for the workflow you're running, plus its SOP.

**Fresh-pull shorthand:** `./scripts/refresh_csvs.sh` → dated GOIT + GGIT +
operators/owners snapshots in `data/` (tracker tabs `header=2`, operators/owners tab
`header=1`). Re-derive the column→index map each run; the schema drifts.

**How they fit together:** Triage (§1) writes a memo picking the next batch. Four
research engines stage findings as JSON, one run dir per mode under the scope's
`batches/<scope>/staging/`:
Reconcile (§2), **Country Sweep** (§3 — THE research engine, legs selected per run),
Discovery (§4), Update (§5 — small targeted fixes). The **Handoff Packet** (§6)
assembles *everything currently staged* for a country+commodity — plus its own
wiki-alignment / route-integrity / mechanical-QC legs — into an actions workbook
the researcher works from + an evidence workbook (audit trail). The Annual packet
(§7) is a *recipe*: Sweep `in-dev` preset + Discovery + Handoff. **Route creation**
(§8) stages candidate route *geometry* (`ROUTE_CANDIDATE` `<PID>.geojson` files) that
§6 auto-carries — the one workflow whose deliverable targets the routes repo, not the
sheet.

**Staged JSON is the canonical pending-state.** Every staging run dir MUST write a
store file (`staged_resolutions.json` / `staged_new.json` / `staged_updates.json`)
whose `meta.scope.country` + commodity make it auto-discoverable
(`staged_store.discover_staging_dirs`) — a storeless dir is invisible to every
downstream assembly. Narrative counts in country notes / CLAUDE.md are regenerated
with `scripts/staged_summary.py`, never hand-maintained.

**Batch artifacts — scope-first layout.** Everything for one country+commodity
lives under `batches/<country-slug>-<commodity>/` (e.g. `batches/egypt-gas/`):

- `staging/<mode[-qualifier]>/` — one dir per run: `annual`, `ref-sweep-operating`,
  `discovery`, `update-<topic>`, `qc`, `route-creation[-<qualifier>]`, …
  Reconciliation inputs are `staging/recon-<source>-<date>/` (no store file —
  deliberately invisible to discovery; route scripts scan them separately).
- `deliverables/` — current workbooks:
  `pipelines_batch_<YYYYMMDD>_<HHMM>_ET[_<scope>]_<mode>.xlsx`
  (stamp via `TZ=America/New_York date "+%Y%m%d_%H%M_ET"`; never overwrite).
- `archive/` — lifecycle is by MOVE: when a batch is applied to the sheet or a
  workbook is superseded by a regeneration, move the staging dir / old xlsx here.
  Anything still in `staging/`+`deliverables/` is live pending work, by definition.
  `archive/retired-<date>/` holds research Baird declared outdated: history only, never moved back or staged from (list in `CLAUDE.md` → Pending country items).

**Research coverage tab — update at the start and the finish.** Mark the country and fuel `in progress` when a sweep, discovery run, or full pass starts, and `done` when the whole country is covered and the accepted results are on the sheet: `python scripts/research_coverage.py set --country "<C>" --fuel <fuel> --status "in progress"|done`. No need to ask; the rule is in `CLAUDE.md` → Workflow router.

**Review-app batch — ask at every delivery.** `batches/review-app/manifest.json` lists which
countries the review app shows (`review_app/README.md`). After delivering any batch (§2–§8) for a
country+commodity, run `python review_app/scopes.py check --country <C> --commodity <c>`. Exit 3
(never answered, or "later") → ask Baird in plain prose, "Add <C> <c> to the review app?
Y / n / later", and record the answer with `scopes.py set … yes|no|later` (the manifest is a repo
file: commit it with the batch). Exit 0 → don't ask: an included country's new staging dir comes
in on its own, a declined one stays out. The owner-style normalization store is the one scope that
is not a country: `scopes.py check --country '*' --commodity both` (tracker-wide; it joins both
commodities' builds once included).

Then run `python review_app/build_all.py --check` and rebuild and republish whatever it lists as stale or unmarked before the delivery note goes out (`review_app/README.md`, "Artifact version"). Hooks in `.claude/settings.json` run the same check at session start and before a stop.

`batches/INDEX.md` is the whole-tree lookup — regenerate it with
`python scripts/staged_summary.py --index` after adding/moving anything; never
hand-edit it.

---

## §1 Triage (memo)

1. Fresh pull. 2. Gap analysis (methodology Phase 1) + staleness flags + recon
backlog + `python scripts/staged_summary.py --all` (what's already staged and
awaiting application — don't re-research it). 3. Write
`notes/triage-<YYYY-MM-DD>.md` with options (workflow + scope + sweep legs).
Present; **stop and ask** before spinning up any batch. Detail: Triage SOP.

---

## §2 Reconcile against a scraped dataset

The pluggable diff engine. `<source>` is any folder under `sources/` — `gulfpub`
(tier 2, global) and `osm` (tier 3, per-country Overpass pulls that must be **fetched
before** the run) today. See the Reconciliation SOP for phase detail.

1. Confirm parameters (SOP §1): `--source`, `--commodity oil|gas|both`, `--country`,
   lifecycle states, geometry pass on (default). Note the source's `scraped_date`.
2. Fresh pull (shorthand).
3. **Ingest** the reference → canonical records:
   ```bash
   python scripts/ingest.py --source gulfpub --commodity both \
     --out batches/saudi-arabia-oil/staging/recon-gulfpub-<DATE>/
   ```
   Reads `sources/gulfpub/manifest.yml` (+ `adapter.py` if present). Spot-check 5
   records vs the raw GeoJSON (status mapped, diameter set, length→km, geodesic
   computed, geometry sidecar present).
   **`geodesic_km ÷ length_km` near 1.609 = the manifest's `length_units` is wrong** — fix the
   manifest and re-run every shipped scope (Reconciliation SOP → Engine invariants).
4. **Reconcile** (match + geometry + diff + score):
   ```bash
   python scripts/reconcile.py --source gulfpub --country "Saudi Arabia" \
     --commodity both --gem-oil data/GOIT_oil_ngl_snapshot_<DATE>.csv \
     --gem-gas data/GGIT_gas_snapshot_<DATE>.csv \
     --staging batches/saudi-arabia-oil/staging/recon-gulfpub-<DATE>/
   ```
   → `match_diff.json` + `route_metrics.json`. Pulls GEM routes from the local
   mirror (else `fetch_route.sh`) for geometry signals.
5. **Route findings (SOP §4):** Additions → Discovery (match-to-existing FIRST);
   value/status disagreements → Update; GEM-only → log. **Do not auto-apply.**
   Author `staged_*.json` resolutions in the run folder as you review.
6. **Build:**
   ```bash
   python scripts/build_recon_workbook.py \
     --staging batches/saudi-arabia-oil/staging/recon-gulfpub-<DATE>/ \
     --output batches/saudi-arabia-oil/deliverables/pipelines_batch_<stamp>_gulfpub-saudi-arabia_reconciliation.xlsx
   python scripts/recalc.py batches/saudi-arabia-oil/deliverables/pipelines_batch_<stamp>_gulfpub-saudi-arabia_reconciliation.xlsx
   ```
   Then present. **Adding a new dataset later = a new `sources/<name>/` manifest;
   the §2 commands are unchanged** (`--source <name>`). A crosswalk against a sweep
   is the `gulfpub` leg of §3, built from this section's `match_diff.json`.

---

## §3 Country Sweep (the research engine)

One scoped pass over **existing rows** (country + commodity + status filter) with
**selectable legs**, staging everything into ONE dir per scope
(`staged_resolutions.json`). Detail: Sweep SOP (`docs/sops/sweep.md`).

| Leg | What it stages |
|---|---|
| `refs` | fill blank `[ref]`s + re-verify filled ones (one validated ref per unit; a 2nd independent preferred) (`REFS_ADDED`/`REVERIFIED`/`DEAD_LINK` (gone, 404/410)/`REF_BLOCKED`/`REF_UNSUPPORTED`/`UNRESOLVED`; incl. operators/owners-tab units). Every `MISSING_REF` unit is OWED a record — sources agreeing with the recorded value is a `REFS_ADDED` carrying that same value, never a no-op (standing rule 4e; gate L + `check_shard_coverage.py`) |
| `fills` | research blank *value* fields — the worklist's `MISSING_VALUE` units (`--owe-fills`), each owed a sourced `FILL` or an `UNRESOLVED` with a note; paired verified ref required (`class_in="FILL"`) |
| `validity` | skeptical existence / duplicate / classification / attribution / spec check (`__VALIDITY__`, read-and-flag) |
| `status-review` | per-segment-row status verdict confirm/change/stale/unclear (`__STATUS__`) |
| `routes` | corridor + sourced-endpoint route suggestions for weak `RouteAccuracy` (`__ROUTE__`; candidates for a human routes-repo PR) |
| `recon` | one crosswalk tab per registered reference dataset (`gulfpub`, `osm`, …) from a scoped §2 recon. Formerly the `gulfpub` leg — that name still works, but it means "GulfPub only" |

**Presets:**
- **`in-dev`** = status-review + refs + validity, scope
  `--status proposed,construction,shelved` (the annual packet's leg A) →
  `…_annual-indev.xlsx`.
- **`deep`** = refs + fills + validity + routes + recon (**gulfpub only — OSM recon is
  PAUSED, Baird 2026-10-02, OSM is not reliable**; see §3's recon-leg block), any statuses — **operating rows are a
  prime target** (duplicate/existence hunting) → `…_deepsweep.xlsx`.
- **`refs-only`** = refs alone → `…_refsweep.xlsx`.

**Two follow-on passes the `validity` leg keeps generating** (own run dirs, same scope,
read-and-flag only; rules + how to build each: Sweep SOP §"Two follow-on passes"):
`staging/redundancy/` resolves the row-by-row *pairwise* duplicate flags into
**cluster-level** `__VALIDITY__` rulings (`python scripts/build_redundancy.py --staging
<dir> --country <C>` reading the run dir's `clusters.json` — the clusters are data, the
emitter is shared), and `staging/cancelled-review/` sweeps the `cancelled` rows
that fall through both the operating sweep and the `in-dev` status filter.

### Common first steps (all presets)

```bash
STG=batches/<scope>/staging/<run>      # e.g. batches/egypt-gas/staging/ref-sweep-operating, batches/egypt-gas/staging/annual
python scripts/build_ref_worklist.py --tracker gas --country "<Country>" \
  [--status proposed,construction,shelved] \
  [--exclude-pids @batches/<scope>/carried_from_<other-country>.txt] \
  [--owe-fills]                      # deep preset: blanks become owed MISSING_VALUE units
  --verify-existing --out $STG/worklist.json
# … research → merge → then, before building the workbook:
python scripts/check_shard_coverage.py --staging $STG/ --all   # every worklist unit reported on? (blocking)
python scripts/sweep_gates.py --staging $STG/   # gates A–M; quote the counts in the delivery note
python scripts/harvest_wiki_citations.py --worklist $STG/worklist.json \
  --out $STG/wiki_citations.json --save-html $STG/wiki_pages
python scripts/attribute_wiki.py --worklist $STG/worklist.json --html-dir $STG/wiki_pages \
  --out $STG/wiki_attributed.json                              # which ref cell each citation supports
python scripts/wiki_prepass.py --staging $STG/ --verify --init-shards   # pre-screen + ledger
```

The worklist joins the **operators/owners tab** (GID 1489950650, ProjectID-keyed)
and emits `Operator [ref]`/`Owner [ref]` units; `--verify-existing` HTTP-checks
existing refs deterministically (no agent tokens). Route/geometry `[ref]` cells are
**out of scope** (dropped by `discover_ref_pairs`). Start research from the
harvested gem.wiki outbound citations — visit gem.wiki, **never cite it**. Every harvested
citation is opened (fetch.py, then Wayback CDX when blocked) and logged in the shard's
`wiki_citations_read`, in addition to open-web research; `check_shard_coverage.py` blocks until
each is accounted for (Sweep SOP §Sequence-3). `attribute_wiki.py` + `wiki_prepass.py` tell the
agent which ref cell each citation supports and whether the page loads and states the figure, so a
citation that states the value is never closed from a weaker open-web source (P0765). **Wiki-citation
recovery pass** for a scope already swept: `build_ref_worklist.py … --owe-fills` (no `--verify-existing`;
the pre-pass verifies the citations), harvest with `--save-html`, `attribute_wiki.py --html-dir`,
`wiki_prepass.py … --verify --write-worklist --init-shards`, then `build_deepsweep_args.py --lean
--wiki-only --no-roster` — agents open only the harvested citations.

**Transit countries share rows** — the second scope swept passes
`--exclude-pids @batches/<scope>/carried_from_<other>.txt` (derived from the other
scope's `staged_resolutions.json`) and checks the run's `EXCLUDED …` line. **Research legs
only, never the recon leg** — `reconcile.py` keeps the full `--country` roster. Why, and the
Uzbekistan/Kazakhstan case: Sweep SOP → Inputs.

### refs-only preset (inline research loop)

Research per ProjectID (Sweep SOP §Sequence-4): rank harvested candidates, verify
each with `url_verifier` (pass `name=`; search in-country languages), one
validated source suffices (≥2 independent preferred), assign tier; stage one resolution per unit into
`$STG/staged_resolutions.json`. **Never auto-apply; no fabricated URLs.**

### deep / in-dev presets (subagent fan-out via `critical-deep-sweep`)

**Token-budgeted? Run it as a lean pass** (`docs/sops/lean_pass.md`): build the worklist to
`worklist_full.json`, cut it with `scripts/lean_worklist.py` (owed set → `worklist.json`, the rest →
`deferred_units.json`), then `build_deepsweep_args.py --lean --groups auto --brief BRIEF.md
--model <m>` and `node scripts/dryrun_deepsweep.mjs <args>` before dispatch. Everything after
dispatch below is unchanged.

```bash
python scripts/build_deepsweep_args.py --staging $STG/ [--status-review]  # JSON → Workflow args
#   --status-review = the in-dev preset (subagents also stage per-row __STATUS__ verdicts)
#   → Workflow({ name: 'critical-deep-sweep', args: <the JSON> })
#     one skeptical subagent per PID writes $STG/rows/<PID>.json
# REQUIRED FOR BOTH PRESETS — seed the ref baseline the merge preserves onto
# (HAS_REF/MISSING_REF + link-rot flags from the worklist). merge_deepsweep_shards.py
# exits with "no staged_resolutions.json or .prior.json" if you skip it, because it
# folds shard output ONTO an existing baseline rather than creating one:
python scripts/seed_resolutions_from_worklist.py --staging $STG/
python scripts/merge_deepsweep_shards.py --staging $STG/
```

Optional **ref-gap pass** (the seed leaves blank refs and refs needing attention red/amber because the
in-dev preset does no ref hunting; to fill those cells (one validated ref each, a 2nd preferred)
in the SAME workbook):

```bash
python scripts/build_refsweep_briefs.py --staging $STG/   # → ref_shards/_briefs/<PID>.json
#   → one research subagent per brief writes ref_shards/<PID>.json. Each brief carries a
#     `contract` block — pass it to the subagent verbatim; every unit is owed a record
#     (standing rule 4e), and check_shard_coverage.py --pid <PID> blocks the agent finishing.
python scripts/check_shard_coverage.py --staging $STG/ --all   # blocking, same as the deep leg
python scripts/merge_ref_shards.py --staging $STG/        # fold onto staged_resolutions.prior.json
python scripts/merge_deepsweep_shards.py --staging $STG/  # re-fold validity/fills/status
python scripts/harvest_sentinel_findings.py --staging $STG/  # harvester LAST — Sweep SOP §Sentinels
```

The order is not cosmetic: the harvester rescues the sentinels `merge_ref_shards.py`
drops with a WARN, and `merge_deepsweep_shards.py` purges them if it runs after —
reconcile the WARN count before shipping (Sweep SOP §Sentinels).

**A deep-sweep agent that died mid-row** (context limit, crash) leaves a PARTIAL shard —
since 2026-09-14 the contract saves every finished record through
`scripts/shard_upsert.py`, so the row is not lost. Before the merge, run
`check_shard_coverage.py --all`, then re-dispatch just the listed PIDs (resume the same run:
`Workflow({scriptPath, resumeFromRunId})` reuses every finished agent; or a follow-up
`critical-deep-sweep` with `pids` = the gap list). The replacement agent runs
`shard_upsert.py --remaining` and researches only the units still owed.

**Recovery pass over an already-merged batch** (non-zero gate L, or gaps from
`check_shard_coverage.py --all`): same recipe, but the subagents write
`ref_shards_recovery/<PID>.json` so a recovery shard cannot overwrite the original leg's,
and the merge takes both directories. Then rebuild the deliverable — a workbook built
before the pass carries none of the recovered refs. Mechanics + the four traps:
Sweep SOP §"Running a recovery pass over an already-merged batch".

```bash
python scripts/merge_ref_shards.py --staging $STG/ \
  --shard-dir ref_shards --shard-dir ref_shards_recovery
python scripts/merge_deepsweep_shards.py --staging $STG/
python scripts/check_shard_coverage.py --staging $STG/ --all
python scripts/sweep_gates.py --staging $STG/            # gate L must read 0
```

The `routes` leg is carried on the shards automatically (`routes[]` →
`__ROUTE__` at merge). The `recon` leg runs **once per reference dataset** — in the
`deep` preset that is **`gulfpub` only while OSM recon is paused (2026-10-02)**. If OSM is ever resumed it needs a
per-country Overpass pull first (see `sources/osm/NOTES.md`); GulfPub is a global
extract already on disk.

```bash
# OSM only: fetch the country+substance extract, then register it in sources/osm/manifest.yml
python scripts/fetch_overpass.py --iso IQ --substance gas --include-lifecycle \
  --out sources/osm/data/ --name osm-iq-gas          # --iso, NOT --area; lifecycle REQUIRED

for SRC in gulfpub osm; do
  R=batches/<scope>/staging/recon-$SRC-<DATE>
  python scripts/ingest.py --source $SRC --commodity gas --country "<Country>" --out $R/
  python scripts/reconcile.py --source $SRC --country "<Country>" --commodity gas --staging $R/
  python scripts/build_recon_crosswalk.py --match-diff $R/match_diff.json --sweep-dir $STG/
done
# → $STG/recon_<source>_crosswalk.json; build_ref_workbook globs them and emits one
#   <Cmdty>_<Source> tab each. Adding a source needs no workbook edit.
```

Read the run's `MATCH_QUALITY` health line before trusting a thin result (Sweep SOP →
recon leg), and triage every unmatched reference record by `Disposition`
(`ROUTE_FOR_EXISTING` / `FRAGMENT_OF_EXISTING` / `NEAR_MISS` / `DISCOVERY_CANDIDATE`),
never as one Additions pile — Reconciliation SOP §4 is the one home for that table.

### Build (all presets)

```bash
python scripts/build_ref_workbook.py --staging $STG/ \
  --output batches/<scope>/deliverables/pipelines_batch_<stamp>_<scope>_<preset-mode>.xlsx
python scripts/recalc.py batches/<scope>/deliverables/pipelines_batch_<stamp>_<scope>_<preset-mode>.xlsx
```

Leads with the paste-ready `<Cmdty>_Backend` + `<Cmdty>_OperatorsOwners` tabs (in-dev:
`<Cmdty>_StatusReview`); layout, paste-back caveat and colour meanings in
`docs/reference/workbook_conventions.md` + Sweep SOP → Output / Tier → color. Present
standalone, or roll into a §6 handoff packet.

---

## §4 Discover new pipelines

Find projects **not** in GOIT/GGIT → `staged_new.json`. Detail: Discovery SOP.
Reconciliation Additions feed here — **match-to-existing first**.

```bash
STG=batches/<scope>/staging/<run>      # may share the annual dir (e.g. batches/egypt-gas/staging/annual)
python scripts/build_discovery_context.py --tracker gas --country "<Country>" --staging $STG/
#   → Workflow({ name: 'country-discovery', args: <the printed JSON> })
#   (optional per-phase models: add modelSearch / modelConsolidate / modelVet to args; fall back to args.model)
#     (strategy fan-out → consolidate/match-to-existing → one vetting agent per candidate)
#   (optional run-specific args: minKm = length floor in km, default 25; 0 = no floor, any sourced length
#     including LengthKnown = 0 for compression-only (the 2026-10-16 data center pass); then run
#     check_discovery_staged.py with the same --min-km. scopeRule = replaces the default transmission-only
#     scope rule; vetRule = extra rule text for every vetting agent; extra = context block for
#     every search agent — territory naming, window, thematic leads. Sliced runs: see
#     batches/russia-gas/staging/discovery-seeds-20260930/build_slice_args.py)
#   (structured leads — OSM/GulfPub recon features — go in args.seeds [{seed_id,name,km,kind,operator,
#     name_hint}], NEVER as a list in `extra`: dedicated seed agents give every seed a disposition in
#     queue.json's seed_ledger (queued/matched/monitor/dropped/already_handled), the consolidate step
#     gates on full coverage with one repair agent, and the run returns seeds_unadjudicated.
#     seedsOnly=true = a coverage re-run; priorStaging=[earlier run dirs] = don't re-research what they decided
#     stopBeforeVet=true = return the queue unvetted for a scope decision (use it when >5 candidate clusters are likely)
#     vetQueue=[{slug,name,note}] = vet only these candidates from an earlier stopBeforeVet run's queue.json (no search or consolidation); launch one chunk at a time
#     a non-OSM seed source sets seedIntro / seedSearch and a per-seed `length` label, e.g. the US EIA seeds:
#     batches/united-states-gas/staging/discovery-seeds-20261002/build_slice_args.py)
#   (retries: seedRetry=true re-researches seeds a priorStaging run left monitor/dropped instead of skipping
#     them; seedBudget = the per-seed search requirement, e.g. "at least 8 searches, end the reason with
#     'Searches run: N.'". Every agent shares one session WebSearch cap (600, refills ~100/hour): keep a run
#     to ~10 seeds an hour, count "Searches run" afterwards and re-queue starved seeds. Never route around
#     the cap. Example: batches/united-states-gas/staging/discovery-datacenter-seeds-20261016/build_retry5_args.py)
python scripts/merge_discovery_shards.py --staging $STG/
python scripts/build_discovery_workbook.py --staging $STG/ \
  --output batches/<scope>/deliverables/pipelines_batch_<stamp>_<scope>_discovery.xlsx
python scripts/recalc.py batches/<scope>/deliverables/pipelines_batch_<stamp>_<scope>_discovery.xlsx
```

Apply the add-threshold (sponsor + geography + concrete step); below → `monitor`.
`url_verifier.py` every URL; `entity_lookup.py` every new owner. New rows render
green on `<Cmdty>_NewRows`; >5 candidate clusters in one country → escalate first.

**Appending the new rows to the live sheet (per-batch authorization only; first run US gas
2026-10-05, 219 rows):**

```bash
python scripts/append_new_rows.py --commodity gas --staging $STG1 --staging $STG2 ...   # PLAN (gws-gem, read-only)
#   219 rows: the tab's blank-name BUFFER rows first (their P-IDs kept), then rows inserted after the grid
#   with the next free P-IDs (checked against every tab with a ProjectID column); the 19 tracker + 13
#   operators/owners FORMULA columns are copied down from the last buffer row (re-rowed, self-tested);
#   When the grid runs out of blank rows it fills rows that hold only formulas first, then inserts new rows after
#   the grid end (first used 2026-12-23, US crude: 21 inserted on Oil/NGL, 109 on operators/owners);
#   refs consolidate onto the real [ref] columns (REF_ALIAS); the owner (+ a bracketed stake) goes to the
#   operators/owners tab as Owner<N>/Owner<N>%, Parent into ResearcherNotes; Researcher=CB, LastUpdated=today
python scripts/append_new_rows.py --apply $STG/../append-new-rows-<date>/plan.json          # ASK BAIRD; gws-gem-write
#   preconditions re-read → notes/sheet-write-<stamp>-append-new-rows-<cmdty>.csv → insertDimension →
#   RAW values + USER_ENTERED formulas → full read-back → candidates marked `applied` in staged_new.json
#   (the review app, the discovery workbook and staged_store then stop offering them); move the plan dir
#   to archive/ afterwards. Diameter is written as TEXT (DiameterInMm regexmatches it); costs/lengths numeric.
```

---

## §5 Update (targeted fixes)

Small, specific batches: named rows, recon value-disagreements, fixes detected by a
handoff packet. (Whole-country "re-verify everything" work is a §3 sweep, not an
Update.) 1. Fresh pull. 2. Confirm scope (Update SOP). 3. Research per methodology
Phase 2 → stage `batches/<scope>/staging/<run>/staged_updates.json` (its `meta`
must carry the scope country + tracker so discovery finds it; the one exception is the
owner-style store, unscoped with `meta.style_only`, which the review app reads as the
tracker-wide scope — every other update store is decided in its workbook). 4.
`url_verifier.py` every URL; `entity_lookup.py` every new owner. 5. Build
`…_<scope>_update.xlsx` (changed cells red); `recalc.py`; present.

---

## §6 Handoff packet (assembly + delivery)

**THE researcher deliverable** for a country+commodity: three QC legs of its own
(wiki alignment, route integrity, mechanical checks) PLUS an assembly of **every
pending staged action** from the scope's prior staging dirs (auto-discovered) —
concerns, status changes, fills, ref work, route suggestions, discovery candidates —
each with `Source packet` provenance, into TWO workbooks: `…_handoff-actions.xlsx`
(only suggested changes + open issues, tab order = work order) and
`…_handoff-evidence.xlsx` (the audit trail — confirmed/known-staged/info rows live
ONLY here). Nothing staged stays buried in an earlier per-leg workbook. Detail:
QC/Handoff SOP (`docs/sops/qc.md`); sidecar contract:
`docs/reference/staged_json_schema.md`.

1. Fresh pull (both the tracker tab and the operators/owners tab).
2. **Leg 1 — wiki alignment** (fetches pages politely, caches to `<staging>/wiki_html/`):
   ```bash
   python scripts/wiki_alignment.py --csv data/GGIT_gas_snapshot_<date>.csv \
     --owners-csv data/GEM_operators_owners_snapshot_<date>.csv \
     --country Egypt --commodity gas --staging batches/egypt-gas/staging/qc/
   ```
3. **Leg 2 — route integrity** (offline; needs `data/boundaries/ne_50m_admin_0_countries.shp`
   + the routes-repo mirror; run from the repo root):
   ```bash
   python scripts/route_integrity.py --csv data/GGIT_gas_snapshot_<date>.csv \
     --country Egypt --commodity gas --staging batches/egypt-gas/staging/qc/
   ```
4. **Assemble** (mechanical checks incl. the `Existence_support` ref-thinness check
   + the `staged_actions.json` full-ingestion sidecar + combined staged JSON +
   Leg-3 worklist). Prior staging dirs are **auto-discovered** by country+commodity
   (`--staged-dir` overrides; assembled packets are never re-imported):
   ```bash
   python scripts/build_qc_staging.py --csv data/GGIT_gas_snapshot_<date>.csv \
     --country Egypt --commodity gas --staging batches/egypt-gas/staging/qc/
   ```
   Re-running after the Leg-3 merge (step 5): add `--sidecars-only`, or the merged
   validity/fills get clobbered (the script guards, but be deliberate). If the
   country has NO prior sweep validity pass, every Leg-3 brief must add the
   existence check for its row (SOP escalation rule).
5. **Leg 3 — targeted research fan-out** on `worklist.json` rows (group rows that
   share a source ladder in `groups.json`, then `python scripts/build_leg3_briefs.py
   --staging <qc dir>` writes `rows/_briefs/`; bake a one-off workflow from the
   packet's research script, one subagent per brief
   resolves the SPECIFIC flagged disagreement, ≥2 independent sources, every URL
   through `url_verifier`). Then:
   ```bash
   python scripts/merge_deepsweep_shards.py --staging batches/egypt-gas/staging/qc/
   python scripts/build_qc_staging.py … --sidecars-only     # refresh the sidecars
   ```
6. **Review, then build.** Optional but preferred: decide the staged lines in the review app
   first (`review_app/README.md`), then build from the decisions. Start the server (every click
   goes to the Google decision store's `log` tab first — `review_app/ledger.py`, standing
   authorization — then to the staging dir's `review_log.jsonl` / `review_decisions.json`; a
   chat decides through `python review_app/ledger.py decide`), decide in the browser, stop it:
   ```bash
   python review_app/server.py --country Egypt --commodity gas      # http://127.0.0.1:8766/
   ```
   **Build** (two files derived from `--output`: `…-actions.xlsx` — tab order =
   work order, `<Cmdty>_Decisions` read FIRST — and `…-evidence.xlsx`, the audit
   trail). Add `--decisions` to honour the clicks (person accepts only on the paste surfaces;
   rejects/suggests move to `<Cmdty>_Declined`; QC SOP → handoff contract); without it the
   build is unchanged:
   ```bash
   python scripts/build_ref_workbook.py --staging batches/egypt-gas/staging/qc/ \
     --output batches/egypt-gas/deliverables/pipelines_batch_<stamp>_egypt-gas_handoff.xlsx \
     [--decisions]
   python scripts/recalc.py batches/egypt-gas/deliverables/pipelines_batch_<stamp>_egypt-gas_handoff-actions.xlsx
   python scripts/recalc.py batches/egypt-gas/deliverables/pipelines_batch_<stamp>_egypt-gas_handoff-evidence.xlsx
   python scripts/staged_summary.py --country Egypt --commodity gas   # drift check vs docs
   ```
   gem.wiki is VISITED for the diff but NEVER cited as a source. Leg-1 wiki diffs never
   reach the review app (Baird 2026-10-02; QC SOP → Wiki-alignment): they stay in the
   workbooks only, and the wiki's value to research is its outbound references, not its
   agreement with the sheet. No GulfPub route
   comparison in this pass (future work; see `docs/research_backlog.md`).

   **Class-level escalations** go in a `notes/escalation-*.md` memo AND
   `<staging>/escalations.json` (`[{title, summary, memo}]` → the READMEs' `ESCALATIONS`
   row) — QC SOP → Escalate.

**Tracker-wide mechanical QC workbook** (global audits, no assembly):
`python scripts/build_qc_workbook.py --tracker oil [--country <C>] --output
batches/<scope>/deliverables/pipelines_batch_<stamp>_<scope>_qc.xlsx` — one sheet at a time for large
scopes (sheet list: QC/Handoff SOP; route/WKT sheet permanently dropped);
`recalc.py`; route fixes to a follow-on §5 Update. **QC detects; Update fixes.**

---

## §7 Annual country update packet (campaign recipe)

Per country: **Country Sweep `in-dev` preset (§3) + Discovery (§4) + Handoff
Packet (§6)**, sharing the annual staging dir for the first two. Rules, verdict
vocabulary, escalation gates: Annual Update SOP (`docs/sops/annual_update.md`).

```bash
# once per campaign (re-run anytime; manual tracking columns survive):
python scripts/build_campaign_roster.py --tracker gas --campaign ggit-2026
#   → campaigns/ggit-2026/roster.csv (pick the next country; track phase status there)

# per country:
#   A) §3 Country Sweep, in-dev preset  → …_annual-indev.xlsx
#   B) §4 Discovery, same staging dir   → …_discovery.xlsx
#   C) §6 Handoff packet                → …_handoff-actions.xlsx + …_handoff-evidence.xlsx
#                                          ← the researcher works from the ACTIONS file
```

Update the campaign roster row; stop at the SOP's escalation gates (>30% status
changes; >5 discovery clusters; a whole missing network class).

---

## §8 Route creation (candidate geometry)

Produces candidate route **geometry** (a routes-repo-valid `<PID>.geojson`) for a
single PID or every weak-`RouteAccuracy` row in a country, by walking a source ladder
(GulfPub sidecar → public GIS/OSM → agent digitization → endpoints great-circle) and
staging it for a **human branch+PR** against `GOIT-GGIT-pipeline-routes`. The agent
never writes the routes repo or the sheet by default — only via the per-batch-authorized
apply in step 6; no coordinate is ever fabricated. Consumes
(does not duplicate) the sweep `routes` leg's corridor/endpoint suggestions. Rules,
rung logic, GCP/RMSE thresholds, packet contents, escalation gates: Route Creation SOP
(`docs/sops/route_creation.md`).

1. Fresh pull, then build the worklist (group by ProjectID; gather existing-route km,
   prior `__ROUTE__` suggestions, GulfPub sidecar hits, facility anchors):
   ```bash
   python scripts/build_route_worklist.py --csv data/GGIT_gas_snapshot_<date>.csv \
     --country Egypt --commodity gas --staging batches/egypt-gas/staging/route-creation/ \
     [--include-medium] [--pids P0436,P3935]
   ```
2. **Agent map/portal research** (non-script, rungs 2–3): find the best public GIS
   layer / published map. **Every URL through `scripts/url_verifier.py`** (GEM URLs
   rejected); new endpoints get a `sources/gis_endpoints.yml` entry + a roster line.
3. Fetch or trace per rung (raw layers land in `fetched_layers/` with `.meta.json`):
   ```bash
   # both fetchers take a DIRECTORY --out + a --name basename → <name>.geojson + <name>.meta.json
   python scripts/fetch_arcgis.py --source rrc_pipelines --bbox <minlon,minlat,maxlon,maxlat> \
     --out batches/egypt-gas/staging/route-creation/fetched_layers/ --name rrc
   python scripts/fetch_overpass.py --area Egypt --substance gas \
     --out batches/egypt-gas/staging/route-creation/fetched_layers/ --name osm_eg   # ODbL flagged
   python scripts/georef.py --gcps gcps.json --trace trace.json --order 1 \
     --max-rmse-km 10 --out .../fetched_layers/P1234_traced.geojson --report .../P1234_georef.json
   ```
4. Assemble one candidate per PID per method (writes the geojson, runs the gate,
   frames replacement + `geometry_signals`, upserts the `ROUTE_CANDIDATE` record):
   ```bash
   python scripts/build_route_candidate.py --pid P3935 --commodity gas \
     --staging batches/egypt-gas/staging/route-creation/ --method sidecar \
     --ref-id gulfpub:gas:20005 --replace
   # rungs: --method gis|osm --geom <fetched.geojson> [--feature-index N|--where-prop K=V]
   #        --method traced --geom <P1234_traced.geojson>
   #        --method endpoints --start <lon,lat> --end <lon,lat> --start-name … --start-ref … --end-ref …
   ```
5. Re-validate (optional) + build the workbook + recalc:
   ```bash
   python scripts/validate_route_candidate.py \
     --candidates batches/egypt-gas/staging/route-creation/candidates.json    # exit = # FAILs
   python scripts/build_ref_workbook.py --staging batches/egypt-gas/staging/route-creation/ \
     --output batches/egypt-gas/deliverables/pipelines_batch_<stamp>_egypt-gas_route-creation.xlsx
   python scripts/recalc.py batches/egypt-gas/deliverables/pipelines_batch_<stamp>_egypt-gas_route-creation.xlsx
   ```

Deliverables: `candidate_routes/<PID>.geojson` (committed) + digitization
`packets/<PID>/` (when RMSE fails) + the `<Cmdty>_RouteCandidates` workbook tab.
Because `meta.mode="route-creation"` and `meta.scope` carry country+commodity, a later
§6 handoff **auto-carries** these `ROUTE_CANDIDATE` records untouched. Refresh the
facility gazetteer (`scripts/refresh_facility_gazetteer.py`) when the GOGET/GOGPT
snapshots in `data/` are stale.

6. **Apply (ONLY on explicit per-batch authorization from Baird — approval never
   carries over; default remains staged-for-human-PR).** Two halves, in order,
   established on the Egypt gas batch 2026-07-30 (merges `0c8c01f4`/`241ef5aa`):

   a. **Routes repo** — gate through ITS OWN QC, branch, merge, push:
   ```bash
   cd ../GOIT-GGIT-pipeline-routes
   python scripts/qc_routes.py <candidate_routes/P####.geojson …>          # REPORT first
   git checkout -b <scope>-routes-<date>
   python scripts/qc_routes.py <targets…> --copy --include <WARN PIDs>    # targets BEFORE flags
   python scripts/validate_geojson.py <copied files…>                     # CI check locally
   git add … && git commit && git checkout main && git merge --no-ff <branch> && git push origin main
   ```
   FAILs are never copied; WARNs need an explicit `--include` (straight-line
   endpoints candidates always undershoot routed length — expected WARNs).

   b. **Sheet route columns** — `scripts/apply_route_candidates.py` (plan phase →
   review → `--apply`). Pull a FRESH snapshot first; the script derives column
   letters from the header, appends (never overwrites) RouteNotes (CB stamp + " — "
   + researcher notes) / RouteCreator SET to `CB`, never appended (gas tab only) / Route [ref] URLs, sets
   RouteAccuracy from the staged suggestion (current cell must be `no route`;
   **`--replace` handles replacement candidates** — rows that already have a route:
   live RouteAccuracy must match the staged `current_route_accuracy`, the notes
   stamp becomes `CB: route replaced (<method>)`, and RouteCreator is SET to `CB`
   (as on every apply), the prior creator surviving in the backup CSV — first used
   Egypt gas 2026-08-04, routes merge `752ab5d3`),
   **sets `RouteType = 'Mapped route (at any accuracy)'`**, and enforces the full
   authorized-write protocol: routes-repo geometry gate, FORMULA pre-check,
   ProjectID match, double-append guard, `notes/` backup CSV (commit it), RAW
   cell-scoped writes via `gws-gem-write`, exact readback verification.

   **THREE-WAY SYNC (cardinal, Baird 2026-07-31): `RouteType`, `RouteAccuracy` and
   the routes repo must ALWAYS agree.** Merged geometry ⇒ `RouteType = Mapped route
   (at any accuracy)` — "at any accuracy" is literal, `very low (straight
   line/schematic)` still counts, and it overrides a stale `Unavailable (cannot find
   route)`. Moving `RouteAccuracy` off `no route` without moving `RouteType` is a
   defect, not a partial apply. The script refuses to write route columns for any
   PID lacking a non-empty geojson in `../GOIT-GGIT-pipeline-routes` (pull it first),
   so a QC-excluded PID stays excluded from both halves. Full table:
   `docs/sops/route_creation.md` → "The three-way sync rule".
   ```bash
   ./scripts/refresh_csvs.sh
   python scripts/apply_route_candidates.py --staging batches/<scope>/staging/route-creation \
     --commodity gas --csv data/GGIT_gas_snapshot_<date>.csv --scope-slug <scope> \
     [--pids P8013,P8014,P8021 | --decisions]   # plan; then re-run with --apply
   ```
   `--decisions` takes the PID list from the `route` lines a person accepted in the review app
   (`review_decisions.json` in `--staging`) instead of `--pids`; giving both is refused, and so is
   a dir with no accepted route line (exit before any plan).
   Then update the country note + CLAUDE.md pending bullet, regenerate
   `batches/INDEX.md`, and commit.

   c. **Verify the sync after every apply** (and to repair older batches):
   ```bash
   python scripts/audit_route_sync.py                       # whole tracker, both commodities
   python scripts/audit_route_sync.py --country China --commodity gas
   # repair rows applied before RouteType was written (plan → review → --apply):
   python scripts/apply_route_candidates.py --staging <dir> --commodity gas \
     --csv data/GGIT_gas_snapshot_<date>.csv --scope-slug <scope> \
     --backfill-route-type --pids P####,P####
   ```

7. **Partials retry (optional, later).** ROUTE_PARTIAL rows are worth ONE re-research
   pass once the original blocker (usually web-search quota) clears: build per-PID
   retry payloads seeding each agent with the prior findings/blockers, fan out
   geographically-grouped subagents, then assemble resolved PIDs via
   `build_route_candidate.py --method endpoints` and refresh the still-unresolved
   ROUTE_PARTIAL records in place. Exemplars from the Egypt gas retry (3/18 resolved):
   `batches/egypt-gas/archive/staging/route-creation/{retry_payload_*,retry_results_*,assemble_retry_candidates.py}`.
   Cross-read the results before assembling — one group's source can resolve another
   group's PID (the P8021 World Bank ICR also named P8014's Zafarana–Kureimat line).

   **A partial is not always a research failure — sometimes it is the bar being set too
   high.** Egypt's 18 three-pass partials cleared in one sitting on 2026-08-10 once Baird
   said every row should carry *at least* `very low (straight line/schematic)`: at that
   tier a settlement- or facility-level anchor pair is the point, not a shortfall. Relax
   *precision* when the deliverable's floor allows it; never relax *sourcing*. Rows with
   only one anchor still stay `ROUTE_PARTIAL`, with the reason in `ResearcherNotes`, so the
   packet states its own coverage. Exemplar:
   `batches/egypt-gas/staging/route-creation-20260810/{build_candidates.py,append_partials.py}`.

---

## §9 Full country pass (composite recipe)

"**Full pass on `<country>`**" is not one sweep — it is the whole-country recipe below,
run identically for Libya gas and Iraq gas (both 2026-07-28) and now the de facto
deepest workflow. Each numbered step is its **own run dir** under
`batches/<scope>/staging/`, so each stays separately reviewable and the §6 packet
auto-discovers all of them. Order matters only where noted.

| # | Step | Run dir | Recipe |
|---|---|---|---|
| 1 | Sweep, `deep` preset, **operating** rows | `ref-sweep-operating/` | §3 |
| 2 | Sweep, `in-dev` preset | `annual/` | §3 + §7 |
| 3 | Cancelled/shelved review | `cancelled-review/` | §3 + Sweep SOP |
| 4 | Redundancy-cluster adjudication (**after** 1–3) | `redundancy/` | §3 + Sweep SOP |
| 5 | Reconcile every registered source | `recon-<source>-<date>/` | §2 |
| 6 | Handoff packet (wiki · route · mechanical · Leg-3) | `qc/` | §6 |
| 7 | Ref-gap re-pass, if step 1–3 left red cells | `ref-gap-repass/` | §3 |

Notes that cost real work to learn:

- **Steps 1–3 detect; step 4 adjudicates.** Don't try to resolve duplicate flags inside
  the row-by-row legs — the decision unit is the cluster, and pairwise rulings contradict
  each other. Step 4 is also where you *retract* your own flags (Iraq: 12 of 16 withdrawn).
- **A class defect needs its own staging dir, not just a memo.** When a finding spans N
  rows (the ASB length units → `iraq-gas/staging/asb-length-units/`, 19 `__VALIDITY__`
  records), stage a per-row record targeting the **editable** cell so the packet actually
  carries the work. A memo alone reaches nobody — and state in it which affected rows are
  staged and which are memo-only (QC SOP §Escalate).
- **Run the recon step even when you expect a null result.** OSM found nothing for Libya
  but exposed three engine defects in `match.py` / `reconcile.py` / `route_compare.py`
  that affected *every* source.
- **A re-run supersedes; it does not append.** Both passes folded in and superseded
  earlier packets, and both produced **retractions** of earlier findings. Archive the
  superseded deliverables (lifecycle is by move) and write the retractions into the
  country note explicitly — a stale finding left standing is worse than no finding.
- Close with `staged_summary.py --country <C> --commodity <c>` + `--index`, and reconcile
  the country note, `docs/research_backlog.md` and CLAUDE.md's pending-items line.

---

**Workflow-launch gotcha (learned on the Iraq pilot, 2026-07):** invoking a saved
workflow by *name* can (a) deliver `args` to the script as a JSON-encoded *string* and
(b) serve a **stale cached copy** of the script that predates same-session edits. The
reliable launch path: bake the builder's JSON directly into a copy of the script
(replace the `const A = …` args line with `const A = <the JSON object>`), `node --check`
it, and launch with `Workflow({ scriptPath: <the copy> })`. Both workflow scripts also
keep the string-tolerant `const A = (typeof args === 'string') ? JSON.parse(args) : …`
guard for the by-name path.
