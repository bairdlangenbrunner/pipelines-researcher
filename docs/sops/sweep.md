# SOP — Country Sweep (the research engine)

One scoped pass over existing rows (country + commodity + status filter) with
**selectable legs** — `refs`, `fills`, `validity`, `status-review`, `routes`,
`recon` (formerly `gulfpub`; now one pass per registered reference dataset —
`gulfpub` only in the `deep` preset; `osm` paused 2026-10-02) — staged into ONE dir per scope. Presets (`refs-only`, `deep`, `in-dev`)
and the command sequences: `docs/workflows.md §3`. This SOP is the operational
rules: the `refs` leg first (the base every preset includes), then the further
legs under "Legs beyond refs".

## The `refs` leg (fill & re-verify every `[ref]`)

Crawl every row and every ref-bearing data point in scope and, for
each one, reach the target: **one link that passes every validation check (works, names
the pipeline, contains the precise data point — checklist in `confidence_tiers.md`) is
sufficient; a second independent one that corroborates it is preferred.**

- **Blank `[ref]` + filled value** → research and add corroborating source URLs.
- **Filled `[ref]`** → re-check the URLs still resolve *and* still contain the value.

**Every unit in the brief is OWED a record** (standing rule 4e — the same contract the
`deep` preset carries, restated here because this leg is the one whose whole worklist is
`MISSING_REF`). Sources agreeing with the recorded value is the deliverable, not a no-op:
emit `REFS_ADDED` carrying that SAME value plus the verified ref(s). `UNRESOLVED` means
nothing was found — never that nothing needed changing, and never that something slightly
different was found (a source agreeing within rounding IS a ref; see the rounding rule
under the `deep` preset below). **`python scripts/check_shard_coverage.py --staging <dir>
--pid <PID>` is blocking here too** — it reads `ref_shards/<PID>.json` `resolutions[]` as
well as deep-sweep `fills[]`, so it gates a refs-leg shard unchanged, and it flags a record
that cannot merge (no `ref_col`, or a `class_out` outside REFS_ADDED/REVERIFIED/UNRESOLVED/
DEAD_LINK/REF_BLOCKED/REF_UNSUPPORTED) separately from one that was never worked — re-key that record, don't re-research
it. `build_refsweep_briefs.py` writes this contract into each brief's `contract` block; pass
it through to the subagent verbatim.

Distinct from QC's link-rot detection: **QC *detects*, the sweep *researches & stages*.**
QC's BroadSweep flags orphan refs (ref filled, value blank); the refs leg fixes the
inverse (value present, ref blank) and re-verifies live refs. Both share the one ref-pair
model in `scripts/ref_pairs.py`.

The deep-research rules live in `docs/reference/source_roster.md` (source hierarchy) and
`docs/reference/confidence_tiers.md` (corroboration, independence); this SOP is the
operational sequence.

## Inputs
- Scope: country + tracker (oil / gas). One tracker per batch.
- Optional `--status` filter (default: **all** statuses, incl. operating).
- Decision for the current program (Baird 2026-09-30): **a single validated source is
  sufficient**; a second is preferred, not owed, so don't spend a search chasing one.
- **Exception: a lone ref that fails a check.** A single ref that FAILS one of the three core checks (it loads, it names this pipeline, it states the value) owes one bounded search for an alternate ref that passes all three (Baird 2026-10-09): one or two quick searches plus the documents already open, never a big spend. Found: the passing ref closes the unit at high, and the partial ref stays beside it when the two mostly agree (drop a proposed partial ref that contradicts the value; an existing one is never removed). Not found: keep the partial ref at its capped tier and say in a short note what was searched.
- **Transit countries share ROWS, so the second scope swept must exclude the first's.** A
  trunk crossing Uzbekistan and Kazakhstan is ONE row that both `--country` scopes select —
  Uzbekistan gas overlaps Kazakhstan gas on **13 of its 31 rows** (the CAC, CA–China,
  Bukhara–Ural and BTBA strings). Re-researching them stages a second record against the
  same sheet cell, and whichever workbook is pasted last wins silently.
  `build_ref_worklist.py --exclude-pids` takes a comma list or `@<file>` (one PID per line,
  `#` comments); **derive the file from the other country's
  `staging/*/staged_resolutions.json`, never by hand**, keep it at
  `batches/<scope>/carried_from_<other>.txt` as the batch's record of what it is not
  accountable for, and note the carried rows in the country note. The run prints an
  `EXCLUDED …` line — never let rows drop silently. **The exclusion applies to the research
  legs ONLY (§9 steps 1–4, 7), never to the recon leg:** `reconcile.py` needs the FULL
  in-country GEM roster on the GEM side, or the excluded rows' reference counterparts
  re-bucket as `DISCOVERY_CANDIDATE` — manufacturing phantom additions out of trunks GEM
  already tracks. Leave `--country` alone there.
- **Slicing a big country by an arbitrary PID list (US gas regions):** `--include-pids` is a
  UNION with the country/status scope, not a filter — passing 50 PIDs still verifies every
  existing ref on all ~300 US operating rows (batch 2 ran 38 min against eia.gov before it was
  killed). Cut the slice with `--country` + `--exclude-pids @<complement>` instead, where the
  complement is every in-country PID not in the slice, built from `CountriesOrAreas` via
  `normalize.split_countries` (lowercased) — the builder scopes country on that column, not on
  `Start/EndCountryOrArea`, so a complement built from the termini lets multi-country rows leak
  in. Keep both files in the run dir (`include_pids.txt`, `exclude_pids.txt`).

## The ref-pair model (group-walk)
`scripts/ref_pairs.py::discover_ref_pairs` re-derives, from the **fresh header every
batch**, which value columns each `X [ref]` sources. A `[ref]` governs the run of value
columns since the previous `[ref]`, minus identity/derived/no-ref columns; when the ref's
name matches a column (exact/prefix) the cluster starts there. Known irregulars (flagged
`irregular:true` for reviewer sanity):
- gas `Location [ref]` sources **both** start and end endpoint blocks (one ref, 8 cols).
- gas `H2RepurposedKmOr% [ref]` → the H2 km/% cols.
- **Owner/operator refs come from a separate tab.** The tracker tab carries the `Owner`/`Parent`
  *value* but has **no `[ref]` column** for it. The real refs live on the **"Pipeline
  operators/owners" backend tab** (GID `1489950650`, header at CSV row index 1), which is
  **ProjectID-keyed** (same `ProjectID`s as the trackers) and has two ref cols whose `[ref]`
  **precedes** its values (opposite of the trackers): `Operator [ref]` → Operator block;
  `Owner [ref]` → Owner1..Owner11(+%). `build_ref_worklist.py` joins that tab by ProjectID
  (`--owners-csv`, default latest `GEM_operators_owners_snapshot_*.csv`; `--no-owners` to skip)
  and emits **two real ref units per in-scope ProjectID** (`tab:'operators_owners'`,
  `kind:'operator'|'owner'`), classified `MISSING_REF`/`HAS_REF` like any other unit — they go
  through the same research + verifier loop. The deliverable routes them to a dedicated
  **`<Cmdty>_OperatorsOwners`** paste-ready tab (ProjectID-keyed, ref-precedes-values), so Baird
  pastes each `[ref]` onto that ProjectID's row of the operators/owners tab — *not* a tracker
  row, *not* `ResearcherNotes`. Because the tab is ProjectID-keyed (not entity-keyed) the ref is
  per-pipeline; no entity-level de-dup. (`discover_ref_pairs` still emits a synthetic
  `kind:'owner'` placeholder for the QC BroadSweep, but the sweep drops it in favour of the join.)
  Full column layout: `docs/reference/gem_schema.md`. **`Owner<N>` is the lowest-level owner of the asset (Baird 2026-10-16)**: the JV, project company or operating subsidiary that holds the pipeline itself, never a parent or intermediate holding company. Don't research parents; when the sheet carries a parent and a validated ref names the lower-level owner, stage the change (`gem_schema.md`). **No owner or operator value, a concern's candidate included, holds two names joined by a slash (Baird 2026-10-16):** split it into `Owner1` and `Owner2` with their shares, or, when the names are one company's old and new names, keep the current one. **A proposed `Owner<N>` value is written
  in the ownership team's style** (`docs/reference/owner_style.md`; `scripts/entity_style.py`):
  trailing short legal form, no punctuation, no trailing acronym (acronym → `researcher_notes` +
  `data/owner_aliases.json`), the team's own spelling on an exact/alias gazetteer hit.
  `check_shard_coverage.py` blocks an un-styled proposal; gate O reports them at delivery.
- **Every column a staged record names must be a real header (Baird 2026-10-09).** Each `values` key, `value_cols` entry and `primary_value_col` is an exact backend or owners-tab column, in every leg. `ConstructionYear1`, `LengthUnits`, `StartState` and `Operator1` do not exist (the real ones are `ConstructionYear`, `LengthKnownUnits`, `StartState/Province`, `Operator`); there is no `Operator1%`. Read the names from the snapshot header, never from memory. `check_shard_coverage.py` blocks a bad one, and `python scripts/fix_staged_columns.py` lists the bad ones across all batches and `--apply` repairs the known slips.
  **`Owner<N>%` is optional (Baird 2026-10-01): leave it blank when no source states a share.**
  A missing percentage never blocks proposing an owner — stage every owner the refs name (a
  multi-party JV is `Owner1`/`Owner2`/`Owner3`) with `%` blank, and a recorded share the refs
  contradict (`Owner1%` 100.00% on a JV) is staged as a blank clear. Don't guess a split.
- **Route/geometry is OUT OF SCOPE.** `RouteType`/`RouteAccuracy`/`RouteNotes` → `Route [ref]`
  is dropped by `discover_ref_pairs` (`SKIP_REF_COLS`); **never research, fill, or re-verify a
  `Route [ref]`.** Pipeline geometry is reconciled against the `GOIT-GGIT-pipeline-routes` repo
  (a separate human branch + PR), not corroborated from media `[ref]` URLs.

## Output (what Baird works from)
Two paste-ready, backend-mirroring tabs lead the deliverable:
- **`<Cmdty>_Backend`** — a **1:1 mirror of the GEM tracker backend, not a diff view**: the
  **FULL backend column set in exact sheet order** (every column, *including* computed/formula
  ones — CapacityBcm/y, LengthKnownKm, StartRegion, CostUSD, …), **one row per in-scope segment
  with the current value prefilled in every cell** from the snapshot CSV. Only *touched* cells
  carry an overlay: the proposed ref(s) on the `[ref]` cell (**color-coded by corroboration
  tier** — green/yellow/red/blue, below) and any proposed value on its value cell. A single
  leading **`SheetRow`** locator column (the tracker's own row number, not a backend field) lets
  Baird find each scattered row. **Paste-back caveat:** the computed/formula columns hold
  *snapshot-computed* values — **do not paste those over the live-sheet formulas**; paste only
  the touched (colored) cells. Built by `_backend_snapshot` + `_backend_view` in
  `build_ref_workbook.py`, which key snapshot rows by the composite `(ProjectID, SheetRow)`
  (a multi-segment ProjectID like P7445 has >1 row — ProjectID alone is not a key).
- **`<Cmdty>_OperatorsOwners`** — mirror of the separate "Pipeline operators/owners" backend tab
  (GID `1489950650`): ProjectID-keyed, with the `[ref]` column **preceding** its values (as on
  that tab); `Operator [ref]` / `Owner [ref]` cells carry the proposed ref(s), same tier colors.
  Paste each `[ref]` back onto that tab by ProjectID — *not* onto a tracker row.

The **`deep` preset** adds `<Cmdty>_Validity`, `<Cmdty>_Fills`, `<Cmdty>_RouteSuggestions`
(routes leg), and **one tab per reference dataset** from the recon leg — `<Cmdty>_GulfPub`,
`<Cmdty>_OSM`, and any source registered later, discovered by glob rather than named in the
builder.
The **`in-dev` preset** leads with `<Cmdty>_StatusReview`.

The `<Cmdty>_Refs_Added / _Reverified / _DeadLinks / _Blocked / _Unsupported / _Unresolved` bucket tabs remain as
supporting detail (full verifications, current-ref, notes) but are not the primary view.

## Sequence
1. `scripts/refresh_csvs.sh` → fresh snapshots (don't sweep a stale CSV). This now also pulls
   the **operators/owners tab** (`GEM_operators_owners_snapshot_<date>.csv`, header at row idx 1).
2. **Worklist** — `scripts/build_ref_worklist.py --tracker <t> --country <C>
   [--province <P> [--exclude-network-regex …]] [--status …] --verify-existing
   --out batches/<scope>/staging/ref-sweep[-<qualifier>]/worklist.json`.
   `--province` scopes sub-country by Start/End province (either terminus; China's
   province batches — idiom + trunk-exclusion regex in `docs/country_notes/china.md`).
   Classifies each row×pair ref cell: `SKIP` (all values blank), `MISSING_REF` (value
   filled, ref blank), `HAS_REF` (ref filled → re-verify) — and, with **`--owe-fills`**,
   **`MISSING_VALUE`** (value blank → the `fills` leg OWES a sourced value or an honest
   `UNRESOLVED`). Always pass `--owe-fills` on a `deep` sweep: without it a blank cell is a
   non-unit nobody reports on, which is how Jiangxi v2 shipped 4 fills against 571 blanks
   (MZ 2026-09-03: "lots of blank data on operating projects"). Default owed stems are
   Length / Capacity / Diameter / Start / Construction / SegmentCost / Pressure / FuelSource /
   Proposal / Operator / Owner; `--fill-pairs <stems|all>` overrides. The run prints
   `fills owed … by status / by column`; **`operating` rows carry the bulk and matter most.**
   It also **joins the operators/owners
   tab by ProjectID** (default latest snapshot; `--owners-csv` to override, `--no-owners` to skip)
   and emits real `Operator [ref]` / `Owner [ref]` units (`tab:'operators_owners'`) classified the
   same way. `--verify-existing` HTTP-checks every existing ref URL up front (tracker + OO;
   deterministic, **no agent tokens**) so most `HAS_REF` units pre-classify live vs dead. It
   passes the row's `pipeline_name` to the verifier, so an existing ref that is live and
   carries the value but **never names the pipeline** comes back `name_absent: true` — an
   advisory relevance flag (an English name won't appear on a Chinese page), and the unit
   is a re-read, not a pass.
3. **Harvest** — `scripts/harvest_wiki_citations.py --worklist … --out …/wiki_citations.json`.
   Start research from the row's gem.wiki page: harvest its **outbound** external citations
   (once per ProjectID). We *visit* gem.wiki but **never cite it** — only the underlying
   URLs (gem.wiki/globalenergymonitor/theodora/abarrelfull/wikidot are filtered out here and at the verifier).
   Expect many harvested links to be dead — verify each before use.
   **Every harvested citation is OPENED and accounted for, first, and in addition to open-web
   research (Baird 2026-10-17, P1451):** the wiki cited two tables stating the sheet's 2 bcm/y,
   nobody opened them, and a 1999 planned volume of "up to 4 bcm" was staged as a change. Read each
   page against every owed unit of the row, not just the one in hand. A dead or blocked link gets
   the full ladder: `scripts/fetch.py <url> --text`, then the Wayback **CDX** index
   (`web.archive.org/cdx/search/cdx?url=…&filter=statuscode:200`; the `archive.org/wayback/available`
   API misses captures CDX has), and an archived snapshot that states the value is a valid ref.
   Each citation gets one `wiki_citations_read` record in the shard
   (`shard_upsert.py --wiki-read '{url, outcome: used|no_value|not_this_row|dead|blocked, note, tried, read_via}'`);
   `check_shard_coverage.py` blocks a shard with an unopened citation, a `used` one no record cites,
   or a `dead`/`blocked` one without both fetch.py and Wayback in `tried`. Shards that predate the
   key only warn.
   **Harvest WITH the inline context and attribute it (Baird 2026-10-17, P0765):** the TurkStream
   wiki page says `Cost: US$7.8 billion` cited to an rferl.org article that states the value and
   passes every check, yet the R7 agent closed SegmentCost from an open-web search at low, because the
   harvest said only what each source *was*, not what GEM cited it *for*. So the harvester now
   keeps the bullet each footnote sits on (`inline`), `--save-html` keeps the pages, and two more
   steps run before dispatch: `scripts/attribute_wiki.py --worklist … --html-dir …/wiki_pages --out
   …/wiki_attributed.json` (maps each cited wiki bullet to the ref column and sheet row it supports,
   with the wiki's value) and `scripts/wiki_prepass.py --staging … --verify --init-shards` (opens every
   distinct URL once, runs the fetch.py + Wayback CDX ladder on failures, screens the text for the
   pipeline name and the sheet's and wiki's figures, pre-writes the ledger records for map-only,
   dead and blocked citations into each shard, and buckets the rest as `verifying` / `wiki_differs` /
   `loads_unchecked` / `prose` in `wiki_prepass.json`). Agents read the candidates for their row from
   that file, so a citation that states the value arrives labelled, not buried in a list. **A failed
   lookup is not an answer (Baird 2026-10-17):** after the pass, run `wiki_prepass.py … --retry-failed
   --write-worklist --init-shards` — it re-opens every dead/blocked citation for up to four rounds with
   growing pauses (live check plus eight Wayback attempts each, exponential backoff), and only a
   404/410 whose archive index answered "no capture" is final (`wayback_state` is recorded per
   citation; `ref_recheck.wayback_lookup` returns found / none / error). **Recovery
   pass for a scope already swept:** `wiki_prepass.py … --write-worklist` cuts a `wiki_only` lean
   worklist (owed = units with a readable wiki candidate; the rest deferred `no_wiki_candidate`), and
   `build_deepsweep_args.py --lean --wiki-only` dispatches agents that open only the harvested
   citations, no open-web search (`critical-deep-sweep.js` WIKI-CITATION RECOVERY PASS). Build the
   recovery pass's `worklist_full.json` WITHOUT `--verify-existing`: the original sweep already
   checked the existing refs, the pass stages only additive refs from the wiki citations, and the
   pre-pass does its own verification of every citation. With the flag the Russia build (285 rows,
   2,307 cited units) ran 3.5 hours on slow Russian hosts without finishing and was killed. Russia gas
   was the first: `batches/russia-gas/staging/deepsweep-wiki-recovery-20261017/`.
4. **Research loop (per ProjectID):**
   - **HAS_REF:** if `--verify-existing` shows all URLs live AND containing the value AND
     the page names the pipeline → **Re-verified (blue)**, done — one validated source is
     enough.
   - **MISSING_REF / degraded HAS_REF:** rank harvested candidates (link text/context vs
     the value + source tier in `source_roster.md`), `url_verifier.verify_url(url,
     any_of=surface_forms(value), name=<pipeline/entity name>)` each — **`name=` is
     mandatory, not optional**: it is the relevance check. A page that contains the number
     but does not name THIS pipeline (its FULL name — "A–B", not a page about A or about B, and
     not a page about the parent system when the row is a segment) is not a ref for it. The
     verifier records `name_found` on every verification; when the name is in another script
     (Chinese/Arabic/Cyrillic) pass the `OtherLanguage*` name too, or read the page and
     encode the hand-confirmed match as `name_found: true` with the matched string in `note`.
     A `[ref]` whose page doesn't name the pipeline is MZ's 2026-09-03 finding #3 — the
     merge caps such a unit at `low` (`merge_qc.relevance_qc`) and `sweep_gates.py` gate I
     lists it. Keep the live + value-present + pipeline-named ones. **For status, don't gate on the status token**: a page describing
     the line operating/expanding/inaugurated/transiting gas confirms `operating` by
     inference (§ Verifier false-negatives → Content). If the verifier flags a short/stub
     body, **re-fetch the full text** before deciding. If gem.wiki
     citations are insufficient, web-search down the source hierarchy — those URLs also
     pass `url_verifier`. **Exhaust the harvested list against every blank/weak cell** — a
     citation captured to `wiki_citations.json` but never matched to the data point it
     supports is a miss (e.g. Iran P5984's pgjonline "Rasht–Chelvand … completed" was
     harvested but not staged onto `Status [ref]`). A harvested URL whose page confirms the
     value is fillable even as a lone source (yellow), per `confidence_tiers.md`.
   - **Read every document you open to EXHAUSTION — for every column, and for every
     sibling row.** A source found for one cell is a source for every fact on its page: when
     an approval notice found for `Status [ref]` also states length, diameter, investment,
     construction start and commissioning, stage it onto `Length [ref]`, `Diameter [ref]`,
     `SegmentCost [ref]`, `Construction [ref]` and `Start [ref]` too (as `REFS_ADDED` where
     the value is on the sheet, as a `FILL` where the cell is blank). Then check the run's
     other in-scope rows: a page about the trunk usually names its branches, and a page about
     segment I usually states segment II's numbers. Jiangxi v2 shipped P4777's length, cost and
     construction date `UNRESOLVED` while the Sina article staged on P4776 stated all three
     (MZ 2026-09-03, finding #2). The one limit is the aggregate-vs-segment rule: a SYSTEM
     figure is not a ref for a SEGMENT cell — say so in notes and file `__VALIDITY__` rather
     than stage it. Record in `researcher_notes` which other cells/rows the document served.
   - **One validated ref per data point is sufficient; two is preferred.** Once a source
     passes every validation check the unit is done at `high` (green) — no second-search note owed
     (Baird 2026-09-30, superseding MZ 2026-09-03 finding #4's "second search is owed"). Take
     a second when it is cheap (the document at hand, one quick search; different publisher
     and document class, never a restatement) — it sets `independent`, and a STATUS CHANGE needs
     it to be green. `sweep_gates.py`
     gate K counts the single-source `REFS_ADDED` (informational, not debt); gates A/C still
     flag a row or a batch resting on one origin.
   - **A lone ref that fails a check owes one bounded search for an alternate (Baird 2026-10-09).** A single ref that FAILS one of the three core checks (it loads, it names this pipeline, it states the value) owes one bounded search for an alternate ref that passes all three (Baird 2026-10-09): one or two quick searches plus the documents already open, never a big spend. Found: the passing ref closes the unit at high, and the partial ref stays beside it when the two mostly agree (drop a proposed partial ref that contradicts the value; an existing one is never removed). Not found: keep the partial ref at its capped tier and say in a short note what was searched.
   - **Search in the country's language(s), not just English.** Seed from the row's
     `OtherLanguage*` name columns and transliterations (Saudi → Arabic: Aramco Arabic
     press, Argaam, SPA). Foreign pages still pass `url_verifier`; the "contains the value"
     check leans on language-agnostic tokens (numbers, years, diameters). Record the source
     language in `ResearcherNotes`.
   - **Corroboration & tier:** one validated link is enough; a second **independent** one is
     preferred. Assign the tier
     per `confidence_tiers.md` (independence, the single-confirming-source-is-fillable rule,
     and the `independent` field are all defined there); none verifiable = `UNRESOLVED` +
     `ResearcherNotes`, never a fabricated URL (standing rule 2).
5. Stage one resolution per unit (`class_out` ∈ `REFS_ADDED` / `REVERIFIED` / `DEAD_LINK` /
   `REF_BLOCKED` / `REF_UNSUPPORTED` / `UNRESOLVED`, `proposed_refs`, `verifications`, `tier`, `independent`, `source_language`,
   `researcher_notes`, `harvested_from_wiki`; carry `tab` through for owner/operator units) into
   `batches/<scope>/staging/ref-sweep[-<qualifier>]/staged_resolutions.json`.
   **A ref you cannot confirm is a concern, never a removal (Baird 2026-10-02).** `DEAD_LINK` /
   `REF_BLOCKED` / `REF_UNSUPPORTED` with no `proposed_refs` means: the recorded ref could not be loaded
   or read, or does not state the value, and no other ref backs the SAME value. Leave the value and
   the ref alone, put what happened in `researcher_notes` in plain words, and expect a person to
   open the ref. Never propose dropping it. A different ref that backs the same value is a minor
   change (`REFS_ADDED`, value unchanged). Refs that back a NEW value are a major change.
6. **Build** — `scripts/build_ref_workbook.py --staging batches/<scope>/staging/ref-sweep[-<qualifier>]/
   --output batches/<scope>/deliverables/pipelines_batch_<stamp>_<scope>_refsweep.xlsx`; then `recalc.py`;
   present. Leads with the `<Cmdty>_Backend` and `<Cmdty>_OperatorsOwners` paste-ready tabs
   (see **Output** above), bucket tabs follow. `<stamp>` from
   `TZ=America/New_York date "+%Y%m%d_%H%M_ET"`; never overwrite.

## Verifier false-positives — a shard's own "it loaded" is not proof either (2026-10-17)
The Russia R2 shard for P0753 (Nord Stream) wrote `"status": 200, "ok": true` for six nord-stream.com pages. In its own note on the same entry it said the live page was blocked and it had read an Internet Archive copy. The old nord-stream.com site had been replaced by a one-page stub, so every deep link on it returned 404. Nothing downstream re-opened the links. The review page showed the cost line as high, and ten dead links reached the sheet on 2026-10-15 with other P0753 lines. Baird found it by clicking one. These are the habits from the follow-up pass that caught the rest. They are the default for every research leg:
- **Cite the URL you actually read.** If the live page would not load and you read a Wayback copy, cite the `web.archive.org/web/<timestamp>/<url>` address. Cite the live URL as well only if it loads through `fetch.py`. Never write `status: 200` or `ok: true` for a page you did not load yourself. A note that says "blocked", "404", "timed out" or "read via Wayback" beside a 200 is a contradiction, and it is a defect.
- **Every proposed ref is re-opened by a script, not by trust.** `scripts/ref_recheck.py` checks every proposed ref through the full `fetch.py` ladder, with a week-long cache in `work/`. Only a 404 or 410 counts as dead. `check_shard_coverage.py` blocks a shard with a dead proposed ref (`dead_refs`), and `review_app/push.py` skips any accepted line that would write one. `ref_recheck.py --staging <dir> --fix-wayback --apply` swaps a dead ref for its newest Internet Archive capture that loads.
- **A Wayback capture can be the later stub.** Before citing a capture, confirm that it states the value. If the newest capture is the replacement page, use an older one that still holds the original.
- **One dead link on a site means checking every link on that site.** Old corporate and project sites are replaced all at once. Grep the shard, every pending store (`ref_recheck.py --all-pending`) and the live sheet's `[ref]` cells for the same host. Fixing a cell that is already on the sheet is a sheet write, so ask first.
- **Read the whole page, not just the article body.** Key-facts boxes, sidebars, spec tables and captions carry values. offshore-technology.com's project pages put "Estimated Investment €7.4bn" in a box at the top, which a reviewer can miss. Search for every way the value can be written: `€7.4bn`, `7.4 billion euros`, `€7.4-billion`, `7,400 million`. `url_verifier.surface_forms` now adds the billion and million forms for any value of a million or more, so the screen finds them.
- **Quote the sentence that states the value.** The verification `note` carries the words from the page ("Estimated Investment €7.4bn", key-facts box), so a reviewer who opens it knows where to look. A note that says only "confirms" is not enough when the value sits outside the article text.
- **When one cell is challenged, check the whole row.** Re-open every ref on the row and its sibling rows from the same source, both the staged ones and the ones already pushed, and report each. Do not stop at the one cell that was challenged.

## Verifier false-negatives — a `url_verifier` FAIL is not proof of anything
`url_verifier.verify_url` can fail a URL that is a **live, legitimate source that supports the
value**. The substring check is a **screen, not the verdict** — *you* read the page and make the
call. Two families of false negative:

**Liveness false-negatives** (page is live; never class `DEAD_LINK` — that means 404/410 ONLY; a page that loads is `REF_UNSUPPORTED`, one you could not fetch is `REF_BLOCKED`; `scripts/ref_classes.py` derives it from the verification statuses and the merge re-derives any shard label). **Eight families now**, and
the hit rate is not marginal: the Iraq ref-gap re-pass (2026-07-28) found **33 of 41 "dead" refs
were false negatives** (an earlier Iraq sweep: 6 of 27). Treat a `REF_BLOCKED`/`REF_UNSUPPORTED` classification as a
hypothesis you still have to test by hand. **Standing rule (Baird, 2026-07-30): a once-working
existing ref is NEVER dropped from its `[ref]` cell because it fails from here** — geo-blocks,
anti-bot 403s/WAFs, and timeouts are access problems, not deletions; only a confirmed-deleted
page (HTTP 404/410) may drop out of the cell. **And `[ref]` cells are additive (Baird
2026-10-01):** a proposed ref is appended beside the existing one, never written in its place
— so never describe an existing ref as "replaced" in `researcher_notes`, not even one that
failed the value check; say what it fails and let the new ref sit beside it. The workbook
builder enforces this mechanically (`_annotate_kept_refs` in `build_ref_workbook.py` keeps every
not-proven-dead current URL in the cell ahead of the proposed refs; `review_app/push.py` keeps
the live cell text verbatim and appends), so a blocked origin gets its Wayback snapshot *added*,
never swapped in as a replacement:
- **A 403 is not a finding; run the ladder first (2026-10-16).** Before any note says a page was blocked, 403, or could not be fetched, run `python scripts/fetch.py <url> --head 2000` (curl, then `curl_cffi` TLS impersonation, then Chrome clearance) and read the whole page. offshore-technology.com 403s plain clients and reads on the impersonation rung; the P0278 agent called it blocked and a 36 in system diameter went unstaged. Name the route that worked in the note. `check_shard_coverage.py` blocks a blocked/403 note that does not mention `fetch.py`.
- **JavaScript application shells (2026-10-01).** A single-page app serves the same ~2 KB HTML
  for every URL and loads the content afterwards, so the verifier sees a 200 with nothing in it.
  `verify_url` now returns `js_shell: True` (not a content miss, not a deletion) and
  `ref_classes` files it as `REF_BLOCKED`, never `REF_UNSUPPORTED`. For `oilandgaswatch.org`
  `/pipeline/<id>` pages the verifier reads the site's own data record instead
  (`/api/01-01_PIPELINES/data/<id>`; `fetch_route` says so), so the value check runs on real
  content. Found on P6011: the existing Proposal ref was staged REF_UNSUPPORTED while its
  record carried the open-season notice that supports the value.
- **401 bot-walls.** Some live pages (e.g. `iraq-businessnews.com`) return HTTP 401 to the
  verifier's UA. Confirm the page manually / via a normal browser; if genuinely live, cite the
  **Wayback Machine** snapshot (`web.archive.org/web/…`) — which itself passes the verifier — and
  note the bot-wall in `ResearcherNotes`.
- **Ligature-encoded (esp. Arabic) PDFs.** The "contains the value" substring check can't read
  contiguous Arabic in ligature-encoded PDFs, so a live official document (e.g. a SCOP report at
  `opc-storage.oil.gov.iq`) gets marked `DEAD_LINK` falsely. Verify with `pdftotext` before
  discarding; if the value is present, keep the ref and record the language.
- **SSL cert-chain errors — now handled automatically (2026-08-11).** Some live hosts serve an
  incomplete/misconfigured certificate chain (seen: `pgjonline.com`, `eeer.org` bare host, and
  **`adilet.zan.kz`**, the official Kazakh legal database). `verify_url` used to return a bare
  `request failed: SSLError`, which read as a dead link; it now **retries once with TLS
  verification off** and stamps the verdict with `insecure_tls: True` plus a reason note. So an
  `insecure_tls` verdict means **the page IS live** — never class it `DEAD_LINK`, and never drop
  the ref over it; note the cert issue in `ResearcherNotes` (identity unconfirmed, content read).
  **Blast radius:** every ref check run before 2026-08-11 misclassified these hosts. In Kazakhstan
  gas it was **51 of 105** ref cells (45 `SSLError` + 5 `ConnectionError` + 1 `ReadTimeout`, and
  **zero** 404s) — the operating leg went 55 → 63 all-live once fixed. Any earlier country whose
  worklist shows `SSLError` link-rot flags is suspect; re-run the worklist rather than trusting it.
- **Large PDFs.** A token FAIL on a big PDF (OPEC ASB editions, ministry annual reports) is **not
  evidence the source lacks the value** — the verifier may never have read far enough into the
  document. Extract with `pdftotext` and search the table yourself before ruling.
- **Client-rendered document viewers (DocumentCloud and friends).** The viewer page is an
  empty SPA shell, so a fetch returns markup with none of the document's words in it — a
  false "value not found" on a document that plainly contains the value. Go to the asset
  endpoint instead: `assets.documentcloud.org/documents/<id>/<slug>.txt` (also `.pdf`).
  Found 2026-09-04 reading the Texas RRC T-4 permit for P0268. The general move — for any
  JS-only page, look for the underlying data/asset URL rather than scraping the shell.
- **Spreadsheet refs (`.xlsx`/`.xls`) — handled automatically since 2026-09-04.** An `.xlsx` body
  is a ZIP, so before the fix every content and `name=` check against one matched binary soup and
  came back a false negative. `verify_url` now extracts cell text (openpyxl, pandas/xlrd fallback)
  exactly as it does PDF text, and an unreadable workbook reports `spreadsheet: True` with "not a
  content miss" rather than a miss. This mattered immediately: EIA's
  `EIA-NaturalGasPipelineProjects_*.xlsx` is the most-cited document in the US gas cohort, and it
  was reporting `name_found: False` for pipelines listed by name in its own rows.
- **A cost recorded as the MIDPOINT of a range the page states — handled automatically since
  2026-09-30 (`*Cost` columns only).** The manual (Cost, CostUnits) says a range of costs is
  recorded as its average, so the page states "4,5 до 13,6 млрд долл." and the sheet holds
  9,050,000,000 — a value no substring screen can find. The page was live (200), the value check
  missed, and the unit was classed `DEAD_LINK` (the old single class conflated "needs attention" with
  "didn't load"; split 2026-09-30 into `DEAD_LINK` = 404/410 only, `REF_BLOCKED`, `REF_UNSUPPORTED`). The P0734 agent
  then searched the page for the midpoint itself and wrote "page states no cost figure", filing a
  false spec-accuracy concern. `verify_url(midpoint_of=…)` (`url_verifier.range_midpoint_match`,
  wired in `build_ref_worklist.py` for `*Cost` primary columns) now accepts a range whose average
  is the value, and stamps `midpoint_range`. For a cost miss on a live page, search the page for
  the ENDPOINTS (any pair of figures near "cost/стоимость/оценк"), never the recorded figure alone.
  Worklists built before this date may carry the same false flag on cost cells.
- **A missing `name_found` is UNKNOWN, never `False`.** `relevance_qc` caps a unit at `low` when no
  ref names the pipeline, so treating "the verifier could not read the document" as "the document
  does not name it" turns a parser failure into a downgraded ref. Where a shard's verifications
  lack the field, backfill it from evidence — `scripts/backfill_name_found.py` re-fetches each ref,
  passes the row's aliases, and leaves anything it cannot read unstamped.
- **Always pass the row's `OtherEnglishNames` to a name check.** That column exists to record what
  everyone else calls the pipeline, and the operator's own page usually uses the alias: Williams
  writes "Transco", never "Transcontinental Gas Pipeline", and EIA lists P2499 as "Carlsbad Gateway
  Pipeline", not "Agua Blanca". Checking the GEM name alone reads both as pages about some other
  pipeline. `backfill_name_found.py --csv <snapshot>` joins the column automatically.
- **In US gas the row's real identity is often its `SegmentName`, not its `PipelineName`** — and a
  name check run against `PipelineName` alone then misses every page about the actual segment.
  P6584 is filed as "ANR Gas Pipeline" with `SegmentName` "Offshore Grand Chenier System"; NGI
  ("the Grand Chenier System is composed of four pipeline segments totaling 39.74 miles") and OGJ
  ("Grand Chenier (30-in. OD, 700 MMcfd)") both name it outright, and the subagent reported both
  as the wrong pipeline (2026-09-11). Same failure class as the missing-alias bullet above, one
  column over. **A page that names the row by its `SegmentName`, its acronym, or a former name DOES
  name it** — stamp `name_found: true` with the matched string in `note`, and say which name
  matched. The deep-sweep dispatch prompt carries this clause verbatim; keep it there.
- **After a merge, re-run the backfill over the merged store, not just the shards.** The CARRIED ref
  records (`class_in` `HAS_REF`/`MISSING_REF`, reverified when the worklist was built, before
  `name_found` existed) live only in `staged_resolutions.json`, so a `--shards rows` pass never sees
  them and gate I' flags them at delivery. `backfill_name_found.py --staging <dir> --shards store
  --csv <snapshot> --apply` is the merge-chain step that closes them; it also reads each unit's own
  `pipeline_name` where the store carries one, so a multi-row PID gets the right variants per unit.
- **A `name_found: False` on a page that is plainly the right pipeline means the ALIAS is missing
  from GEM — fix the data, never the gate.** P0257 is filed as "Sur de Texas-Tuxpan Gas Pipeline"
  with a blank `OtherEnglishNames`, so seven refs to offshore-technology.com's profile of the same
  line came back `False`: the page publishes the English translation, "South Texas-Tuxpan"
  (2026-09-04). The tempting repair — let the check match a distinctive token like "Tuxpan" — is
  the one repair you must not make: matching a single endpoint proper noun re-admits precisely the
  failure the gate exists to catch (a page about endpoint A cited for the "A–B" row, MZ on Jiangxi
  v2). Correct the verification from re-verified evidence, and stage the alias into
  `OtherEnglishNames` so the next sweep never asks the question again.
- **A NON-ENGLISH page and an English GEM name never matched at all, and nothing said so**
  (Russia R1, 2026-09-15). Two independent defects in `url_verifier._name_present`, both fixed:
  the matcher folded the page to `[a-z0-9]`, so a Cyrillic page folded to nothing and no Russian
  source could ever name its pipeline; and it required EVERY token of the GEM name, including the
  descriptor tail ("… Gas Pipeline", "… Gas Condensate Field"), which a Russian page states as one
  of its own words (`газопровод`, `ГКМ`). Now the page is romanized with the reconciler's own
  `normalize.translit_cyrillic` and retried (Cyrillic→Latin is near-deterministic; guessing which
  Cyrillic spelling an English name came FROM is not), and only the DISTINCTIVE tokens are required
  — `normalize._NAME_STOP` plus `url_verifier._DESCRIPTOR_EXTRA`, local to the verifier so widening
  it never moves a committed recon run. The endpoint proper nouns are still all required, so the
  "page about endpoint A cited for the A–B row" failure the gate exists for is untouched.
  **What this does NOT fix: a TRANSLATED name.** `Сила Сибири` romanizes to `sila sibiri`, which is
  not `Power of Siberia` by any amount of fuzz — so for a non-English scope the agent must pass the
  source-language name as a `name=` form (`verify_url` takes a LIST), and the tracker's
  `OtherLanguage*` columns are where it comes from; `backfill_name_found.py --csv <snapshot>` joins
  them automatically. **When the matcher itself changes, a stale `name_found: false` is not
  evidence** — `backfill_name_found.py --recheck-false` re-evaluates only the falses (a true is
  never re-checked) and reports how many flipped.
- **CAPTCHA / bot / IP-block interstitials that return HTTP 200.** The response is a challenge or
  access-denied page, not the article, but nothing in the status code says so. Pair this with the
  stub-body flag below: a 200 whose body is short *or* reads as a challenge is an unread page, not
  a missing value. **`verify_url` now detects these itself and returns `blocked: True`** — but note
  the fix landed in two halves, and until **2026-08-16** detection only ran when an expected-content
  needle was supplied. A bare `verify_url(url)` reachability screen — which is how most `[ref]`
  cells get checked — returned a plain `ok=True, reason='200'` on a page nobody had read. Seen on
  `energybase.ru`, which serves «Доступ ограничен» naming the caller's IP and ASN. **A `blocked`
  verdict is emphatically NOT a deletion**: keep the ref and add a Wayback capture alongside.
- **JS-gated stubs.** The server returns a 200 shell and the article text is injected client-side,
  so the substring check sees an empty article. Fetch the rendered page (or a Wayback capture,
  which usually snapshots the hydrated HTML) before concluding anything.
- **A `ConnectionError` you caused yourself — never fan out verification at web.archive.org.**
  Re-verifying Ukraine's 390 staged URLs at 10 concurrent threads (2026-08-16) got our IP
  connection-*refused* by the Internet Archive: `ConnectionError … [Errno 61]`. Fifteen Wayback
  URLs sitting in `proposed_refs` failed, including captures that had returned 200 minutes
  earlier and still do. **The verifier reports this identically to a dead ref**, so a burst of
  Wayback failures in one run is a rate-limit signature, not link rot — re-test a known-good
  capture serially before believing any of them. Keep archive.org verification serial with a
  pause; the throttle outlasts the run by several minutes. Same shape as the SSL family above:
  a transport failure on our side is never evidence a page is gone.

**Content false-negatives** (page is live *and supports the value*, but the dumb substring check
misses it):
- **STATUS is inferred from context, not matched literally.** Do **not** require the status token
  to appear on the page — a page saying the line carries gas / is being expanded / was
  inaugurated confirms `operating`, and a status `any_of` miss is **expected**, not
  disqualifying. Rule + the P5984/eurasianet worked example: `confidence_tiers.md` → "Status is
  inferred from context".
- **Stage the source's own unit (Baird 2026-10-02).** Equivalence is for *checking* a ref against the sheet; the value you
  PROPOSE is recorded as the source states it (1,750 miles = `1750` + `mi`, never `2816.35` + `km`), and `*Units` changes
  with it. Put any conversion in `ResearcherNotes` only.
- **VALUES are often phrased in prose / equivalent units — do the equivalence yourself.**
  "an additional 6 BCM of natural gas to be exported to Egypt annually" fully supports
  `Capacity = 6` + `CapacityUnits = bcm/y` — "annually" / "per year" / "a year" **is** the
  `/y`, and spelled-out units ("billion cubic meters") and convertible figures
  (600 MMcf/d ≈ 6.2 bcm/y) count too. The substring check only hunts for the literal
  number/unit tokens and misses all of these. **Never write "the existing ref doesn't
  support the value" off a failed substring check alone — read the passage and quote it in
  `ResearcherNotes` either way.** (This is the Egypt P3620 failure: energy-sea.gov.il
  states the 6-BCM-annually figure verbatim, but the note called the ref unconfirmable.)
- **DATE columns can be supported by the source's own dateline.** An official announcement
  of a proposal/approval dated May 2023 supports `ProposalYear = 2023` (and the month)
  even if "2023" never appears in the body — the event's date IS the article date. Note
  which milestone the date attaches to (first floated vs formal approval).
- **NAME spelling varies by transliteration.** Backend `Chelavend` vs page `Chelavand`, `Kordkuy`
  vs `Kordkoy`, etc. Pass the pipeline/entity name to the verifier via **`name=`** (fuzzy on by
  default: `name_forms` + difflib token matching), instead of relying on an exact substring. Don't
  reject a source because the outlet spells the name one letter off.
- **Truncated / stub fetches.** A 200 with a suspiciously short body (`< _MIN_BODY_CHARS`, 1500)
  is almost always a block page / cookie wall / **archive interstitial** / partial fetch — **not
  the article**. `verify_url` now flags this ("re-fetch full text (body only N chars …)"); when
  you see it, **pull the FULL page text** (rendered/browser fetch, another mirror, or a proper
  Wayback capture) before concluding anything — never bank a "value not found" from a stub. *This
  is the specific mistake that produced the wrong "eurasianet doesn't name the line" note: the
  archive fetch returned ~3 KB of interstitial, and that was treated as the article.*

No mode is a fabricated-URL exception (standing rule 2) — you must still *confirm the page is real
and supports the value* (by full-text read, `pdftotext`, `curl`, or a real Wayback capture) before
keeping the ref.

## Legs beyond refs: `fills` + `validity` (the `deep` preset)
**Subagent brief:** start every fan-out from `docs/sops/templates/deep_sweep_brief.md` (copy to the
run dir as `BRIEF.md`, fill the scope slots, delete no rules) — it carries the four review rules
(relevance / exhaustion / owed blanks / second source) and the record contract. Hand it to
`critical-deep-sweep` as **`args.extra_brief` — INLINE, the whole file**. It is ~30KB per batch and
the temptation is to pass a path instead; that was tried on Russia R2 (2026-09-15) and **8 of 8
agents never opened the file**, going straight to Step 0. An agent reliably runs the Step 0 commands
it is handed and reliably reads what is already in its prompt; it does not reliably go fetch a
document it was merely told to read, and the brief carries the scope's source ladder, language rules
and blocked hosts — a skip is silent research damage, not a visible failure. `args.extra_brief_path`
still exists as a fallback; don't reach for it to save orchestrator context.

The combined mode (`workflows.md §3`, `deep` preset): in one pass per row, do the standard
refs leg **plus** (a) research and fill **blank value fields** with paired refs, and (b)
**critically confirm the existing data points and judge each pipeline's validity /
existence**. **(a) is an OWED set, not an opportunistic one:** the worklist's
`MISSING_VALUE` units (`--owe-fills`, step 2) are the fills leg's worklist, and every one
ends as a sourced `FILL` or an `UNRESOLVED` with a note saying what was searched — the same
contract as a `MISSING_REF`. Never force a number (a weak Capacity stays blank rather than
fabricated), but never skip a blank silently either; the delivery note reports
`fills owed / filled / unresolved` by status, and `sweep_gates.py` gate J lists owed blanks
with no record at all.

**The symmetric rule, and the one that was missing (Baird 2026-09-09): a `MISSING_REF` unit
is owed a record exactly as a blank is.** The sheet already holds the value; the `[ref]` cell
is empty; supporting it is what this leg is FOR. When the sources agree with the recorded
value, that agreement is the deliverable — a record carrying the same value, the verified
ref(s) that state it, and `class_out="REFS_ADDED"`. Confirming a value in shard prose and
emitting no record is indistinguishable from never checking it, and it is not a hypothetical:
the four 2026-09 US gas batches dropped **218 units across 47 rows** that way, every one on a
row whose documents the subagent had already opened, while `MISSING_VALUE` — the only class
the contract named and gate J counted — ran at 0–1%. Same agents, same runs; the only
variable was whether the contract carried a per-unit emit rule. Two enforcement points, both
required: **`scripts/check_shard_coverage.py --staging <dir> --pid <PID>`** blocks each
subagent before it finishes (it names every unit left without a `fills[]` object), and
**gate L** catches at the store what slipped past. Note the asymmetry that hid this for so
long — a dropped blank leaves no record, so gate J catches it by absence, but
`seed_resolutions_from_worklist.py` seeds every `MISSING_REF` unit, so a dropped one survives
as an empty `UNRESOLVED` that reads exactly like honest failure. Gate L splits it by whether
`researcher_notes` is empty: notes = somebody looked, no notes = silence.

**Shards are saved as they are researched, not at the end** (`scripts/shard_upsert.py`,
2026-09-14). The Russia R1 pilot showed that "write your shard early" in a brief is read as
optional — 7 of 9 running agents had nothing on disk after 30+ minutes — so an agent that hits
its context limit on unit 12 of 15 lost the whole row and its replacement redid all 15. The
deep-sweep contract now opens with `shard_upsert.py --init` + `--remaining` and requires every
finished record (`--fill` / `--validity` / `--status-review` / `--lead`, `--summary` last) to be
upserted the moment it is done; the helper is the shard's only writer (atomic temp+rename,
replace-on-key: `ref_col` + `sheet_row` for fills, so a later source simply overwrites an
earlier UNRESOLVED). Two consequences for the orchestrator: (1) a PID whose agent died keeps
its partial shard, and re-dispatching that PID (resume the run, or a small follow-up
workflow) researches only the units `--remaining` lists; (2) placeholders are still
forbidden — an UNRESOLVED with notes reads downstream as "searched, found nothing", and one
without notes fails coverage as silent — so a saved record is a finished record.
`check_shard_coverage.py` stays the gate; the helper never validates content.

**A sourced FILL supersedes the carried record for the same cell, and gate I judges the
replacement.** When a fill re-sources a ref cell, its refs ARE that unit's refs; the carried
`HAS_REF`/`MISSING_REF` record documents only the ref being replaced, so failing the fill's cell
on the superseded ref is a false positive. US gas A1 (2026-09-11) opened with gate I at 25, of
which 21 were carried EIA `data.php` refs whose cells already had a fill with pipeline-naming
refs. `sweep_gates.py` now builds a `superseded` key set from every verified sourced FILL
(`project_id`, `sheet_row`, `ref_col`) and skips the carried record for that key. The other four
were real and were closed the only honest way — the fills went to `UNRESOLVED` with a note saying
what was searched (P0173: every ref named the Delfin project, never the bypass segment itself).

The **workbook** honours the same rule as of 2026-09-15 (`_resolve_superseded` in
`build_ref_workbook.py`). It did not before, and the gap was visible: the merge folds a shard fill
onto its seeded baseline only when the fill is *ref-only*, so a fill that also proposes a new value
(`StartYear1` unchanged, `StartMonth1` added) is staged as its own FILL and the baseline stays
behind — reaching the bucket tabs as a blank-note row reading "could not reach 2 working sources"
for a cell the Fills tab had resolved with two high-tier refs. A **MISSING_REF baseline is dropped**
(its `[ref]` cell was empty by definition, so the FILL carries everything it held); a **HAS_REF
baseline is kept and annotated** `SUPERSEDED — …`, because the dead or unreadable ref being replaced
is information that lives nowhere else and only a confirmed 404/410 may drop out of a `[ref]` cell;
a baseline carrying the agent's own notes is left exactly as written. Found QC-ing Russia R2:
16 dropped / 37 annotated there, 21 / 43 on R1, and **31 staging dirs outside Russia carry the same
stubs** — all staged-not-applied, so a rebuild is a scope decision, not an emergency.

**A `values` entry is CELL CONTENT, never a recommendation about the cell** — gate M. Every entry
in a record's `values` dict lands in a tier-colored backend cell whose only purpose is copy-paste,
so `"downgrade from 'high' to 'low (…)' pending redigitization -- staged geometry covers only
~14% …"` gets pasted verbatim into the live tracker. Write the bare vocabulary value
(`low (subnational, imprecise, or unranked)`) and put the rationale in `researcher_notes` /
`recommendation`, which the cell comment already renders. If the value belongs to a *different*
tab, stage it there rather than narrating it here: an `Operator` correction is its own
`Operator [ref]` FILL onto the operators/owners tab, not a sentence inside a status review.
Hand-fixed once on US gas batch 5 (`7e75f26`), recurred on Russia R2 P5539, now gated.

**An owner/operator record is recognised by EITHER marker.** Worklist ref units carry
`tab: "operators_owners"`; a subagent-authored FILL for the same cell usually carries only
`ref_col: "Operator [ref]"`. The workbook's `_is_oo()` accepts both, because judging on `tab`
alone sent Russia R2's single headline finding to no paste surface at all — the tracker Backend
mirror excluded it by `ref_col in OO_PRIMARY` and the operators/owners tab did not draw it in.

**Precise value over rounding (Baird 2026-09-30).** When 2+ independent validated refs agree
on one precise figure and the sheet's uncited value differs — P2227 recorded 842 km, the
Turkish ministry page and the BOTAS annual report both 845 km; P4039 recorded 139.00 mi, an SEC
exhibit and the FERC FEIS both 139.5 — the refs' figure is the finding: stage the unit as a
VALUE CHANGE (`class_in: "FILL"`, `class_out: "REFS_ADDED"`, `values` = the refs' figure, both
refs, the old value and its provenance in `researcher_notes`). "Within rounding, so the sheet
value stays" is not a ruling available to the agent when two refs say the same thing. A ref
that states the sheet's value exactly always stands (the sheet is then cited, not wrong), and
refs that disagree among themselves, a single ref, a ref that only rounds ("approximately
19.5"), a unit conversion of the same figure (70 mi ↔ 112.65 km) or a nominal-vs-outer
diameter designation (DN1200 ↔ 1220 mm, 32 in ↔ 813 mm) are NOT two refs agreeing on a
different figure — they fall through to the fallback below.

**Fallback — a source that agrees within rounding is a ref, not a non-answer.** 51.97 mi +
0.5 mi against a recorded 52 mi, 38.5 against 39, $10.7M against $11M: `REFS_ADDED` at
medium/high carrying the SHEET's value, with the discrepancy in `researcher_notes` (and a
validity `spec` concern if material). `UNRESOLVED` means nothing was found — never that
something slightly different was found. The limit stays the aggregate-vs-segment rule: a
SYSTEM figure is never a ref for a SEGMENT cell. Prioritise `operating` rows — a blank Length/Diameter/Capacity/
StartYear on an operating line is the gap the researchers see first. Same standing rules —
still read-and-stage only. **Operating-status rows are a legitimate deep-sweep target** (not
just in-dev) — Baird often runs a deep sweep on operating pipelines specifically to catch
**redundant/duplicate** entries, so the existence/duplicate leg can be the *driving* reason.

Two further legs run on request (both were standing expectations for the Iraq gas sweep):
- **(c) Route suggestions when `RouteAccuracy` is weak.** For rows whose `RouteAccuracy` is
  `no route` / `low` / `medium`, search for and *suggest* a route at **corridor + endpoints**
  depth: named endpoints + **sourced** lat/lon + a corridor description. Delivered as candidates
  on a `<Cmdty>_RouteSuggestions` tab for a **human routes-repo branch + PR** — never
  auto-replaced, and **never fabricate coordinates** (null coords, flagged, if unsourced). This
  is the one route work that is *in scope* for a deep sweep; route *geometry `[ref]` cells*
  (media URLs for `RouteType`/`RouteAccuracy`/`RouteNotes`) stay out of scope. See
  `docs/reference/route_conventions.md`.
- **(d) Reference-dataset cross-comparison.** Fold in a reconcile pass against **every**
  registered dataset in scope — GulfPub / PE World Map by default in the `deep`
  preset (OSM paused 2026-10-02: not reliable) — to catch pipelines GEM is **missing**, geometry GEM **lacks**, and rows where
  **GEM's data disagrees**. Delivered as one `<Cmdty>_<Source>` tab per dataset. Traps:
  a scraped **"addition" is often a mislabel, not a miss** (the 2 GulfPub-only Iraq gas additions
  were Iran pipelines with `country=Iraq` — verify the `country`/endpoints before treating an
  addition as discovery); **`Capacity_mmcfd` is a constant `300` placeholder** in the GulfPub gas
  schema — never a capacity corroboration; and **OSM's `osm_id_key` is not unique** across
  differently-merged ways, so `ingest.py` suffixes collisions `#2..` and warns — a warning there
  means cross-scrape identity for that dataset is unreliable until the manifest's `oid_field`
  is fixed.

**Tooling status (all four legs are built in):** legs (a)/(b) and the `_Validity`/`_Fills`
tabs are wired into the committed `critical-deep-sweep` workflow + `build_ref_workbook.py`.
Legs (c)/(d) are now committed too: `merge_deepsweep_shards.py` folds each shard's `routes[]`
into `__ROUTE__` records (`class_out` `ROUTE_SUGGESTED` when both endpoints are coordinated,
`ROUTE_PARTIAL` otherwise), and `build_ref_workbook.py` renders `<Cmdty>_RouteSuggestions`
whenever they're present. For the recon leg, run the scoped recon (`ingest.py` →
`reconcile.py`) **once per source** then `build_recon_crosswalk.py --match-diff
<recon>/match_diff.json --sweep-dir <staging>/`; `build_ref_workbook.py` globs
`recon_*_crosswalk.json` and emits one `<Cmdty>_<Source>` tab each. Nothing here is
auto-applied.

**A reference route is presumptively real pipe** — every unmatched reference record
carries a `Disposition` (`ROUTE_FOR_EXISTING` / `FRAGMENT_OF_EXISTING` / `NEAR_MISS` /
`DISCOVERY_CANDIDATE`) and is worked by it, never dismissed wholesale; the table, the
`partial` Coverage guard and the License (ODbL) credit note live in the Reconciliation SOP §4.

**Check the run's health before believing a thin result.** `reconcile.py` emits
`MATCH_QUALITY` when the name and geometry axes are both mostly dead — unnamed reference
features against routeless GEM rows — which is OSM's normal condition and produces a
convincing-looking zero. Iraq gas 2026-07-28: 52 features, 0 overlaps, top composite
0.438 against a 0.45 threshold. The remedy is the admin-area signal (`geoarea_weight`,
set per-dataset in the source manifest so committed runs elsewhere stay reproducible),
never a lowered threshold.

**Critically confirm, don't just check ref liveness (standing requirement).** A re-verified
`[ref]` is not the goal; *a confirmed value* is. For every non-trivial data point (status,
length, diameter, capacity, endpoints, owner/operator, classification, dates) actively ask
whether independent sources **agree with the GEM value**, not merely whether a live page
mentions the pipeline. When sources **materially disagree** with GEM, that is a finding —
raise a `__VALIDITY__` record (`verdict="concern"`), never a silent `REVERIFIED`. Beyond
per-value confirmation, take a skeptical pass on every pipeline and flag:
- **existence** — no independent evidence the pipeline is real (possible hallucination / a
  GEM-only entity entered from a misread source);
- **duplicate** — likely the same physical pipe as another GEM row under a different name/relabel;
- **classification** — not a transmission line at all, or wrong commodity (e.g. an NGL line
  recorded as dry gas, a gathering/process/feeder line recorded as a trunk transmission line);
  **A gathering or distribution line is a CHANGE, not a concern (Baird 2026-10-02):** `PipelineType`
  has `gathering` and `distribution`, so when the evidence says that is what the line is, stage a
  `PipelineType` fill/change record with its refs, never a `__VALIDITY__` classification concern
  (`review_app/clean_accepts.py` still treats a type-only classification concern as scoped to
  `PipelineType` so it never holds the pipeline's other lines). Raise a concern only when the
  question is genuinely open (a person must confirm, or it may not be pipe at all).
- **attribution** — wrong owner/operator, province, FuelSource, or endpoint. When the evidence supports a specific corrected value (an owner that was acquired, a wrong province), ALSO stage the change as its own FILL record with its refs and the old value in `researcher_notes`, so the reviewer can accept it as a major change next to the item; a concern with the fix only in its `recommendation` leaves nothing to accept (Baird 2026-10-08, P0164 Owner2). The same holds for any concern type whose evidence names the corrected value. A location that is more specific than the recorded one and sits inside it (a town inside the recorded county, a county inside the recorded state) is staged the same way, as a major change at high tier once a validated ref names the finer place: it refines the recorded value rather than contradicting it, so there is no conflict to lower the tier, and it is never left as a verify note in a concern (Baird 2026-10-08, P0155 EndLocation Robeson County to Pembroke).
- **spec** — length/diameter/capacity that independent sources contradict.
  Not a spec concern: a past `FIDYear` on a `Pre-FID` row — `FIDYear` records planned years too
  (`gem_schema.md`, FIDYear gotcha).

### Two follow-on passes the `validity` leg keeps generating (Libya + Iraq, 2026-07)

Both are separate run dirs under the same scope, not new legs — they *adjudicate* what
the row-by-row legs detected. Both are read-and-flag only.

- **Redundancy-cluster adjudication** (`staging/redundancy/`). The row-by-row legs emit
  *pairwise* duplicate flags ("compare P0483 against P1862"). Resolving those one pair
  at a time is wrong: the real unit of decision is the **cluster** (an aggregate corridor
  row plus its member segments). Detection stays in the prior dirs; adjudication happens
  here, staging one `__VALIDITY__` record per implicated row carrying the **cluster-level**
  recommendation, so the handoff shows one coherent ruling instead of N contradictory pairs.
  Built by `scripts/build_redundancy.py --staging <dir> --country <C>` from the run dir's
  `clusters.json` (or a `clusters/` dir of one JSON per cluster): the clusters are
  country-specific findings and stay in the run dir as data; the emitter is shared. A
  row adjudicated as `concern_type: none` was examined and CLEARED — it stages as
  CONFIRMED so the next sweep sees the question was asked and answered.
  **Resolve to in-tracker precedent, not invention** — see the aggregate-corridor
  convention in `docs/reference/gem_schema.md`, and cite the precedent rows in the record.
  The pass cuts both ways: on Iraq it **withdrew 12 of our own 16** duplicate/existence
  flags once ASB provenance was understood (`notes/escalation-2026-07-28-asb-iraq-provenance.md`).
  Retracting your own flag is a first-class outcome here.
- **Cancelled/shelved review** (`staging/cancelled-review/`). `cancelled` rows fall through
  both the operating sweep and the `in-dev` preset's `--status proposed,construction,shelved`
  filter, so a country's dead rows go unswept indefinitely. This pass asks three questions
  per row — is the status still right, are the values credible, can each ref cell be sourced
  — staging `__STATUS__` + `__VALIDITY__` sentinels alongside ordinary ref units. Enumerate
  the units from the live header via `ref_pairs.discover_ref_pairs` and read row/value/current-ref
  data from the CSV so nothing is retyped; only findings are authored by hand. Consolidate a
  status ruling into whichever leg already owns that ProjectID so the handoff carries **one
  status decision per ProjectID**.

Schema extensions to `staged_resolutions.json` (and to each subagent shard):
- **`class_in="FILL"`** — a deep-fill record (blank value → researched value). `values`
  carries the filled field(s); `proposed_refs`/`verifications` corroborate them; `class_out`
  is `REFS_ADDED` if a paired ref verifies, else `UNRESOLVED`. `build_ref_workbook.py`
  routes these to a dedicated **`<Cmdty>_Fills`** tab (Outcome = `filled (corroborated)` vs
  `not corroborated / dropped`), NOT the `_Backend` mirror.
- **`ref_col="__VALIDITY__"`** — a per-pipeline validity flag, not a ref (one per flagged
  ProjectID). Routed to a dedicated **`<Cmdty>_Validity`** tab. Emit these structured fields
  so the tab reads them directly (the builder falls back to parsing `researcher_notes` only
  for legacy shards that omit them):
  - `verdict` — `"confirmed (caveat)"` (pipeline is real; lesser caveat noted) or `"concern"`
    (open existence/duplicate/classification doubt). Drives the tab's red/green flag.
  - `concern_type` — one of `existence` / `duplicate` / `classification` / `attribution` /
    `spec` / `none`.
  - `recommendation` — short human-facing next step (e.g. "reclassify as NGL", "merge into
    P####", "verify endpoint before keeping").
  - `contested` (on a `concern`) — `{backend column: candidate value}`: the cells the
    finding disputes, candidate where the evidence names one, `""` where it only says the
    current value is wrong. **This is not optional bookkeeping — it is the only thing that
    puts a concern on the paste surface.** Validity records are filtered out of the
    `_Backend` mirror (they propose no edit), so without `contested` a finding that the
    CURRENT value is wrong renders there as an ordinary untinted cell and the researcher
    pastes straight over it. With it, the builder tints that cell **orange** — the
    anti-tier, outside green/yellow/red/blue — and hangs the finding, candidate and
    sources on it as a comment. Name the exact column (`LengthKnownUnits`, not "units").
    An owner/operator column (`Owner1`, `Owner2%`, `Operator`) tints on the
    `_OperatorsOwners` tab the same way — name it too, not the row. A concern that names no
    column, or only blank ones, still marks the row (`SheetRow` on the mirror, `ProjectID`
    on the paste tabs). Backfill legacy staging with `scripts/backfill_contested.py`.
  - `researcher_notes` — the full finding (authoritative); `proposed_refs` + `verifications`
    — the independent sources backing the judgment (encouraged, even though it is not a ref edit).
- **`ref_col="__STATUS__"` (the `status-review` leg / `in-dev` preset)** — a per-segment-row
  status verdict, staged when the sweep runs with `build_deepsweep_args.py --status-review`
  (workflows.md §3). `verdict` ∈ `confirm` / `change` / `stale` / `unclear`; `values` carries the exact
  column→value edits (`change`: Status + matching date cols, refs required — the year AND month of the event the refs state, and the row's other proposal/construction/start dates checked against the same documents, or a note that the date was not found; Baird 2026-10-16, P0241, enforced by `check_shard_coverage.py`; `stale`: the
  dormancy-rule inference, `ShelvedCancelledType=inferred` AND `ShelvedYear`/`CancelledYear` (newest dated source year + 2 for shelved, + 4 for cancelled; Baird 2026-10-20) force-added at merge; its ref is the
  newest dated independent source on the project, Baird 2026-10-16). Routed to a dedicated **`<Cmdty>_StatusReview`** tab that leads the workbook.
  **A `confirm` on a `proposed` row, or a rival that keeps `proposed`, is age-checked against the 2-year (shelved) and 4-year (cancelled) dormancy rules first** (`controlled_vocab.md` → Status-logic conventions; Baird 2026-10-16, P4449). `check_shard_coverage.py` blocks a `confirm` on a proposed row 2+ years past `ProposalYear` unless the notes address the rule or the evidence is under 2 years old; `python scripts/audit_proposed_age.py` lists every aged proposed row on the newest snapshots beside its staged verdicts.
  Verdict vocabulary + QC rules: `docs/sops/annual_update.md`; full record schema:
  `docs/reference/staged_json_schema.md`.
- **`routes[]` (deep-sweep route-suggestion leg)** — a per-row list of suggested routes for
  `RouteAccuracy`-weak rows, carried on the subagent shard. Each entry:
  `start_name`/`start_lat`/`start_lon`, `end_name`/`end_lat`/`end_lon`, `waypoints[]`,
  `corridor_desc`, `current_route_accuracy`, `suggested_route_accuracy`, `proposed_refs`,
  `verifications`, `tier`, `researcher_notes` (optional `waypoint_note`). **Coords are null
  (flagged yellow) when unsourced — never fabricated.** `merge_deepsweep_shards.py` folds these
  into `__ROUTE__` records (`class_out` `ROUTE_SUGGESTED` when both endpoints are coordinated,
  else `ROUTE_PARTIAL`) and `build_ref_workbook.py` renders the `<Cmdty>_RouteSuggestions` tab.

## Check for a bulk-load provenance BEFORE fanning out (Pakistan, 2026-08)

Cheap first move on a new country: group the rows by `LastUpdated` + owner + `[ref]` set.
If a large share collapses into one narrow window with the **same one or two refs**, the
country is a **bulk load**, and if those refs are *cartographic* (a JPG/PDF network map),
no amount of per-row research will find text naming the individual segments — 51 of
Pakistan's 70 gas rows were one such load, and 63 per-row subagents returned 362
`UNRESOLVED` units and 16 `existence` flags that were really tracking segment obscurity.

**What actually resolves a bulk-load cohort is one document: the operator's own audited
annual report.** SNGPL's *"TRANSMISSION SYSTEM As at June 30, 2018"* (a 270-row line-wise
inventory in its 2018 annual report) accounted for 49 of the 51 rows on name + length +
diameter at two-decimal precision, closing every residual existence question and all three
redundancy flags in a single pass. So on a bulk-load country, **look for that operator's
annual reports, licence schedules and regulator filings before dispatching per-row
research**, and stage the result as its own `register-crosswalk` dir.

Two rules when you do:
- **Control the extraction.** Reconcile your parse against a total the document itself
  prints (SNGPL's grand total, 4,685.92 / 4,190.05 km). A parse that doesn't reconcile is
  a hypothesis. Two of the Pakistan matcher's own bugs — testing only the mainline column
  on rows that carry both, and roman-numeral tokens defeating the name gate — surfaced only
  because the totals were being checked.
- **A better document is not a second origin.** An operator register beats that operator's
  own map by a mile, but it has the same publisher, so it is still `medium`; `high` needs an
  unrelated source (GulfPub tracing the same line) on top. Also expect exact **arithmetic
  composites** where GEM aggregates and the register itemises — a granularity difference,
  never something to "fix".

## At scale (subagent fan-out)
A whole-country deep sweep is too large for one context. Fan out. On a token budget, fan out
LEAN — owed-units-only worklist, family-group agents, ≤20 k inlined brief, deferred ledger:
`docs/sops/lean_pass.md`.
0. **Choose each subagent's model at dispatch time** (global standing rule — see
   CLAUDE.md). The saved workflows (`critical-deep-sweep.js`, `country-discovery.js`)
   fall back to `MODEL = A.model || 'sonnet'` — pass `args.model` to carry the
   dispatch-time choice; baked one-off scripts set `model:` on their `agent()` calls
   the same way.
1. After the worklist + harvest, **bundle rows into small batches** (~4 ProjectIDs each)
   and write one input file per batch under `…/batches/batch_NN.json`.
2. Spawn **one general-purpose subagent per batch**, each handed the same fixed **record
   contract** (the per-unit staged-resolution schema: `project_id, sheet_row, ref_col,
   value_cols, values, proposed_refs, verifications[{url,ok,contains_value}], class_out,
   tier, researcher_notes`, + `tab:'operators_owners'` for OO units, + the `FILL` /
   `__VALIDITY__` extensions). Each subagent researches its rows, runs `url_verifier` on
   every URL itself, and writes its own **shard** to `…/shards/batch_NN.json`. Run in
   background waves.
3. **Validate the contract on the first shard before scaling** — confirm all required
   keys present, zero blocklisted URLs, every `proposed_ref` has a passing verification,
   OO units preserved. Only then launch the rest.
4. **Merge** all shards → `staged_resolutions.json`, computing `meta` (commodity, scope,
   project_ids, n_units, class_out_counts, tier_counts, n_operator_owner_units).

### Sentinels get silently dropped by the ref merge — harvest them back

`merge_ref_shards.py` matches each shard resolution to a baseline record by
`(project_id, ref_col, sheet_row)`. A **sentinel** (`__VALIDITY__`, `__REDUNDANCY__`)
deliberately has no baseline record — it isn't a ref cell, it's the agent answering
"is this row real / is it a double-count?". So the merge prints
`WARN N shard unit(s) matched no baseline record` and **drops them**: the refs survive
and the sourced verdict is lost. These are the highest-value findings in a batch (the
three misfiled Libya condensate lines came from them), so **never wave that WARN through**:

```bash
python scripts/harvest_sentinel_findings.py --staging $STG/    # accepts repeated --staging
```

It appends each dropped sentinel as a proper `__VALIDITY__` resolution (`class_out:
UNRESOLVED` — validity is read-and-flag, never an applied edit) and is idempotent, so a
re-run replaces rather than duplicates. Run it whenever a ref-gap pass rode along with
validity work, and reconcile the count against the WARN.

**It runs LAST in the chain — after `merge_deepsweep_shards.py`, not just after
`merge_ref_shards.py`.** `merge_deepsweep_shards.py` re-folds by purge-and-rebuild, and
its `is_old_deepsweep()` drops every record whose `ref_col` is `__VALIDITY__` /
`__STATUS__` / `__ROUTE__` — precisely what the harvester writes. Harvest before it and
the sentinels are silently zeroed out again (verified on Jiangxi: 2 → 0, no warning).

**The harvester globs `ref_shards/P*.json` — the merge globs `ref_shards/*.json`.** So a
fan-out that shards by BATCH rather than by PID (`batch_03.json`, e.g. when one subagent
carries four rows) satisfies the merge and is **silently invisible to the harvester** — the
refs land, every sentinel vanishes, and nothing warns. Split batch shards to per-PID files
before merging (Jiangxi's `split_shards.py` is the pattern) and check the harvester's printed
resolution count is non-zero when you know the shards carried sentinels.

**A `kind: FILL` record falls through BOTH scripts.** A fill on a blank-value row has no
baseline ref unit either — correctly, since the no-orphan-refs rule means a blank value
column emits no ref unit for the worklist to carry — so `merge_ref_shards.py` drops it for
want of a key, and the harvester only rescues the two sentinels. It is harmless while the
fill is `UNRESOLVED` (no value, no refs), which is why this hid: **a successfully sourced
fill is the one that vanishes.** Fills are `merge_deepsweep_shards.py`'s job and it reads
them from `rows/<PID>.json` as `fills[]`, so route them there. `split_shards.py` sends each
record to exactly one destination **structurally, not on the `kind` tag**: if the worklist owes
no unit at `(pid, ref_col)` then the value column is blank, so the record IS a fill whatever it
called itself. Trusting the tag is not enough — three of Jiangxi's batch-02 records said "FILL
target: LengthKnown is blank" in their own notes and carried `kind: null`, and would have been
lost the moment one of them succeeded. It also joins row identity
(`pipeline_name`/`wiki`/`sheet_row`) back from the worklist, which a fill record doesn't carry.

**Re-sweeping a scope: a CARRIED fill needs the same care, and it has its own way to vanish.**
When a v2 sweep supersedes a v1 batch, the carry step folds v1's `REFS_ADDED` onto v2's units
by `(pid, ref_col)` — and a fill matches nothing, for exactly the reason above. Do not park it
in a side file: **`carried_fills.json` was written by Jiangxi's `carry_prior.py` and read by
nobody**, because `build_ref_workbook.py` takes `pending_fills` from an *actions* packet
(a §6 handoff), not from the staging dir. On a standalone deep-sweep build the file exists,
the count reports "wrote 1 prior fill(s)", and the record reaches no tab. That lost the v1
Jiangxi sweep's one real fill (P4788 `Pressure` = 6.30 MPa, sourced). Put a carried fill back
in the store with `class_in: "FILL"` — the store *is* the fills lane (`fill_res` selects on
that field) — taking the **fresh** `sheet_row` from a sibling record of the same PID, never
the prior run's locator. And reconcile the count across the two runs (`class_in FILL: 9 → 1`
is a question, not a statistic): **a file written by one stage and read by none is a silent
loss**, and the stage that wrote it will report success.

### The refs leg CANNOT change a non-blank value (Jiangxi, 2026-09-10)

`merge_ref_shards.py` writes `class_out`, `proposed_refs`, `verifications`, `tier`,
`independent`, `source_language`, `researcher_notes` and `ref_researched` onto a seeded
record and **never its `values`**. `values` are set only when an unseeded `MISSING_VALUE`
unit is APPENDED as a FILL. That is by design, not a bug: **the refs leg carries a value
only for an owed blank.**

The consequence is a hard routing rule. **A non-blank cell that is simply wrong has exactly
one channel that reaches the deliverable: the `__VALIDITY__` concern** ("QC detects, Update
fixes"). Status changes have their own channel (`status_reviews`, which do carry values).
Writing the corrected value onto the cell's `REFS_ADDED` record looks right, merges without
a warning, and reaches `ref_shards/` and stops — the workbook still shows the old value.
That is how Jiangxi's P4944 start-location correction was staged, chained and rebuilt before
anyone noticed the Backend tab had not moved. When a shard's own prose says "staged as a
`__VALIDITY__` concern rather than a silent change", that conservative choice is also the
structurally correct one.

**A concern whose fix is known does not stay only a concern (Baird 2026-12-30).** After the merge and before delivery, go through the run's `__VALIDITY__` records. Where a source states the right value, stage it as a suggested change in a separate update store (`staging/update-<name>-<date>/staged_resolutions.json`), with its links re-opened and a note that says where the value is on the page. Keep it a concern only when a person has to choose, the sources disagree, more research is needed, or a source already states the sheet's value. `check_shard_coverage.py` reads shards only and passes an update store without looking at it, so call its `check()` on the records directly.

**Put the ruling where a reviewer will see it: the record's `recommendation`.** A
`__VALIDITY__` note runs 1,000–4,000 characters, so the workbook's `Recommendation` column
is the only place an actionable change is legible. `harvest_sentinel_findings.py` honours a
per-record `recommendation` and falls back to its read-and-flag boilerplate when the shard
sets none — so match the record by its NOTE TEXT, never by list index, and state the change
as cells: *"CHANGE 2 CELLS: StartLocation X → Y, StartPrefecture/District A → B"*. Two
limits that are part of the rule: an orchestrator recommendation is **not** a licence to
convert an open question into an instruction (leave the boilerplate on anything genuinely
open — Jiangxi v3 set 7 of 99 on purpose), and a stager that writes one must print
`MARKER NOT FOUND` loudly rather than silently no-op.

### Running a recovery pass over an already-merged batch

A non-zero gate L (or a `check_shard_coverage.py --all` gap list) on a batch that is already
merged is fixed by re-running the refs leg over just the gap units. Four mechanics, learned on
the US gas batches 1-4 recovery (2026-09-09, 70 shards, gate L 258 → 0):

- **Write recovery shards to `ref_shards_recovery/`, never `ref_shards/`.** A recovery shard is
  named `<PID>.json` exactly like the original leg's, so writing them to the same directory
  overwrites the original research (4 of tx's 41 would have gone). `merge_ref_shards.py
  --shard-dir` is repeatable — pass both directories to merge the original and recovery legs
  together: `--shard-dir ref_shards --shard-dir ref_shards_recovery`.
- **A `MISSING_VALUE` unit is never seeded**, so recovery research for one matches no baseline
  record and would be dropped at merge — the exact silent loss the pass exists to fix.
  `merge_ref_shards.py` falls back to `worklist.json` and appends it as a new `FILL` record
  tagged **`leg: "refs"`**. That tag is load-bearing: `merge_deepsweep_shards.py`'s
  `is_old_deepsweep()` purge-and-rebuild strips every `FILL` from the prior store, and without
  the tag it takes the refs leg's own output with it.
- **A sourced record must carry the value its refs state, in `values`** — standing rule 4(e).
  With `values` empty the ref-only fold has nothing to compare against the sheet, so the record
  stays a separate `FILL`: the ref lands orphaned (gate E) and the unit's real record keeps its
  unresearched seed. Stating the value only in `researcher_notes` reads as done and is not.
  `check_shard_coverage.py` now blocks this on deep-sweep `fills[]`; the refs leg's own schema
  carries no `values` (it confirms the sheet's value), so its records are tagged `_leg="refs"`
  and exempt. Except — a `UNREPORTED_BLANK` unit IS the inverse case: the sheet is blank, so
  the refs-leg record must carry the proposed value in `values`, keyed by the unit's
  `value_cols`. `build_refsweep_briefs.py` states this in the contract.
- **`OtherEnglishNames` and the `OtherLanguage*` name columns have no paired `[ref]` column**
  in either tracker schema. The pages that use the name word for word go in the row's `Status [ref]`, appended after the refs already there (Baird 2026-10-16): stage `ref_col: "Status [ref]"` with those pages in `proposed_refs`. An alias with no page found stays ref-less (`ref_col: ""`) and is flagged unconfirmed; the coverage checker and gate E exempt only that case.
- **Sentinels are exempt from both class checks** (fixed 2026-09-10). A `__VALIDITY__` /
  `__REDUNDANCY__` / `__STATUS__` record asserts a *finding about a row* — a redundancy verdict,
  a route-length divergence, a status re-read — not a value for a worklist unit, so it carries
  `value_cols: []` and `values: {}` by construction and takes its class from the sentinel
  vocabulary (`CONFIRMED`/`CONCERN`/`OPEN`/`REFUTED`/`INFO`), not the ref vocabulary. It
  therefore tripped both the `VALID_CLASS_OUT` check ("dropped at workbook build") and the
  sourced-but-empty-`values` check, and both readings were wrong: sentinels never travel the
  ref-fold path at all — `split_shards.py` routes them to `ref_shards/<PID>.json` and
  `harvest_sentinel_findings.py` rewrites `class_out` itself. `validate_shards.py` had always
  exempted them on the same reasoning; `check_shard_coverage.py` now does too. Cost before the
  fix: 96 false class-trips + 87 false `values`-trips across four staged batches (jiangxi v2 and
  v3, libya cancelled-review and ref-sweep-operating), and a hard stop on 80 "unmergeable"
  jiangxi v3 records that were all well-formed. The `silent UNRESOLVED` check still applies to
  sentinels — one with no `researcher_notes` really does say nothing.
- **A run dir that adds its own normalizers must point them at `ref_shards_recovery/` too.**
  `split_shards.py` regenerates `ref_shards/` and `rows/` but never touches the recovery dir —
  which is why recovery output survives a re-split, and equally why a normalizer globbing
  `shards/` never reaches it. Jiangxi v3 gives each normalizer a `--dir` flag and runs the pass
  twice (chain step 1c).

Rebuild the deliverable afterwards — a workbook built before the recovery pass carries none of
the recovered refs, and `build_ref_workbook.py` refuses to overwrite, so take a fresh stamp.

### Merge-time QC normalization (run before `build_ref_workbook.py`)
Subagents are not perfectly consistent; normalize deterministically at merge:
- **Strip any `proposed_ref` whose verification is not `ok && contains_value`** (a
  live-but-non-matching page is not a valid ref — no orphan/unsupported refs).
- **Downgrade to `UNRESOLVED`** any `REFS_ADDED`/`REVERIFIED` record (or a `DEAD_LINK`/`REF_*` one) left with
  zero valid refs after stripping; the `[QC]` message goes to the record's `qc_log`, never its notes (`clean_notes.clean_store`, called before every write).
- **The converse of the strip rule is a shard-authoring requirement, and it is where evidence
  actually gets lost.** `verified_refs` reads the shard's OWN verification objects — it never
  re-fetches — so a manual confirmation of a false-negative page (bot-wall, large CJK PDF,
  prose/unit-form mismatch, engineering-convention equivalence) must be encoded as
  `ok: true, contains_value: true` **plus** a note stating who verified it and how. Recording it
  as `ok: false` with the explanation in prose reads to the merge as "not verified": the ref is
  stripped, the record is then honestly downgraded to `UNRESOLVED`, and the unit reports as
  *no source found* when in fact a source was found and discarded. The downgrade is a real safety
  net, which is exactly why this is invisible — nothing errors. **Check it per batch:** count
  records where `proposed_refs` is non-empty and `verified_refs()` returns empty; that number
  should be zero except for refs deliberately kept in-cell under standing rule 5 (a blocked or
  unparseable page that is not a 404/410 stays in the sheet but must NOT enter a proposal).
  Jiangxi's batch 03 encoded 14 confirmations as `ok: false` where batches 01/04/05 encoded the
  same situations correctly, zeroing 11 of its records — 31 of 47 refs kept before the fix, 45
  after, on the highest-yield batch of the five.
- **The same defect, one notch quieter: an `ok` object with no `contains_value` key at all.**
  A missing key reads as false exactly as `ok: false` does, and `null` reads as false too — so a
  record whose verifications are all `{url, ok: true, note}` loses every ref. Russia R1 (the
  campaign's pilot, 2026-09-14) shipped **203 such records across 18 of 32 shards**: two wrote no
  `verifications` array at all, eight omitted `contains_value` on every `ok` object, eleven
  omitted `name_found`. The merge turned ~110 fully-researched sourced records into `UNRESOLVED`
  and threw their refs away; gate E noticed 26 of them, on two rows. Repairing them downgraded
  **nothing** — every proposed ref stated its value once actually read — which is the proof the
  defect was purely encoding. `check_shard_coverage.py` now blocks all three shapes, so a shard
  cannot leave a subagent carrying them; brief the rule explicitly as well (the R2 brief leads
  with a "THE VERIFICATION OBJECT IS THE DELIVERABLE" section).
- **`status_reviews[]` walks the same filter, and the coverage checker used to miss it.**
  `merge_deepsweep_shards.py` runs `verified_refs()` over a status verdict's `proposed_refs`
  exactly as it does over a fill's, then rewrites the verdict to `unclear` when nothing
  survives — so an unkeyed status ref loses a proposed Status change, not just a citation. Same
  pilot: P1783 and P4111 each staged two live, on-point refs with `contains_value` unset, and
  P6710 proposed `operating` ← `construction` off four named outlets while staging **no URL at
  all** (the agent named them only in prose). `check_shard_coverage.check_findings()` now covers
  both shapes plus the no-refs-on-a-sheet-moving-verdict case. **`validity[]` is deliberately
  NOT checked** — the merge carries a concern's `proposed_refs` through unfiltered, so an
  unverified validity ref is not dropped and flagging it is a false alarm (72 of them on R1).
- **Watch field semantics** — e.g. drop `FuelSource="Natural Gas"` fills (`FuelSource` is
  the upstream field/plant, not the fuel type; `gem_schema.md`).
- Re-assert the pre-delivery invariants (below) on the merged file: 0 unverified refs,
  0 blocklisted URLs, every UNRESOLVED has a note.

## Writing the notes

**Notes** (`researcher_notes`, `recommendation`, `monitor_reason`) follow the shared guide `../gem-review-app/docs/notes_style.md` plus `docs/reference/notes_style.md`: a short first paragraph, then labeled sections of short lines, each source with its URL and where the value is. Both workflow prompts, the brief template and `build_refsweep_briefs.py` carry the short version, so a hand-written dispatch prompt must too.

## Tier → color
Applied to each `[ref]` cell on the `<Cmdty>_Backend` and `<Cmdty>_OperatorsOwners` tabs (and the tier cell on the bucket tabs):
green = validated (one ref passing every check; a status change needs 2+ independent) · yellow = a caveat, or a single-source status change · red = low/none ·
**blue = re-verified existing ref (no action)** · red Current-ref cell (DeadLinks tab) = link gone (404/410) · amber (Blocked / Unsupported tabs) = could not be fetched here / loads but the screen missed the value.
A residual red cell after the pass = no independent source supports the current GEM value
(often a value disagreement), not merely unsearched.

## Standing rules (echoed)
Visit-but-**never-cite** gem.wiki/globalenergymonitor (rule 1) · **never theodora** ·
**never A Barrel Full / abarrelfull.wikidot.com or any wikidot.com page** (tertiary
aggregators; `url_verifier` rejects them — read for leads only, cite the underlying source) ·
every URL through `url_verifier` (even ones that worked last batch) · no orphan refs ·
**no fabricated URLs** (rule 2) · nothing auto-applied — the xlsx is a candidate set Baird
pastes manually.

## Pre-delivery checks
Run **`python scripts/sweep_gates.py --staging <run dir>`** on the merged store and quote its
counts in the delivery note. It is read-only and advisory (gates A–M): A source diversity per
row · B false `high` · C `high` leaning on a dominant document · D `independent` flag vs
verified refs · E orphans · F banned/GEM · G harvested pool URLs never opened on a still-
`UNRESOLVED` row · H recovered Save-Page-Now origins unopened · **I relevance** (sourced
units whose refs do not name the pipeline, and units where nobody checked) · **J owed blanks
with no record** · **K single-source `REFS_ADDED`** (informational — green, but not yet independent) ·
**L uncited values never worked** (`MISSING_REF` units whose record is still `UNRESOLVED`
with no refs AND no notes — J's twin, the silent-skip counterpart for values the sheet
already carries) · **M prose where a pasteable value belongs** (a `values` entry that is a
recommendation about the cell rather than the cell's content — it would be pasted verbatim into
the live tracker).
A non-zero I/J/K/L is not a blocker but the count goes in the delivery note verbatim — it is
what the researcher will find, so say it first. **L is the exception in spirit**: unlike the
others it measures work not done rather than work done thinly, so a non-zero L means the
batch is unfinished — run the recovery pass before delivering. Catch it earlier with
`python scripts/check_shard_coverage.py --staging <run dir> --all`, which names the units
shard by shard and is what each subagent is required to pass before finishing. Then: README present; every `Proposed
ref(s)` cell verified (HTTP 200 + value present) and free of GEM/theodora/abarrelfull/wikidot;
tier colors correct; Unresolved units have a `ResearcherNotes` reason and no fabricated URL.
Full checklist: `docs/sops/qc.md`.

## Escalation gates
Stop and report rather than mass-producing low-value rows if: a large fraction of
MISSING_REF units end **Unresolved**, or the harvester hit-rate is very low, or a whole
class of values looks systematically unsupported (likely a schema misread, not a finding).

## Iterate
Expect Baird to challenge specific refs. Acknowledge, re-search with verified sources,
regenerate — **do not defend** wrong findings (standing rule 3). Never set `LNGCT_NO_BROWSER` anywhere (agent prompts, retry loops, scripts, doc commands): it skips the Chrome rung and turns readable pages into false "blocked" results (Baird 2026-10-19; the wiki recovery pass agents had written their own fetch loops with it set). Any pass that ran with it owes a re-check of its blocked and dead citations through the full ladder.
