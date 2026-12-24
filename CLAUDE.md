# Pipelines Researcher — operational guide

Backend scaffolding for an agentic research + reconciliation workflow that helps
maintain Global Energy Monitor's open-access pipeline databases:

- **GOIT** — Global Oil Infrastructure Tracker (crude oil + NGL pipelines, worldwide)
- **GGIT** — Global Gas Infrastructure Tracker (gas pipelines)

Deeper coverage in MENA, US, Iran, Iraq, Saudi Arabia. Researcher initials in the
tracker: **CB** (Claude bot — the agent's own initials, not a human researcher). The agent **never writes to the routes repo or the live Google
Sheet by default** — every batch produces a reviewable Excel deliverable + staged
JSON that Baird applies manually. Both are writable only on **explicit per-batch
authorization** (see the hard requirement below): sheet writes as a mechanical
pre-verified one-off, and §8 route candidates via the apply recipe in
`workflows.md` §8 step 6 — never as a blanket way to "apply" batches.

Where things live — **read on demand as the workflow dictates, not all at once**:

- **Research methodology** (*what* to research) lives in the SOPs + reference: source
  hierarchy `source_roster.md`, tiers `confidence_tiers.md`, discovery search + route
  research `sops/discovery.md`, targeted research `sops/update.md`.
- **SOPs** (operational *how*): `docs/sops/` — `triage.md`, `reconciliation.md`
  (pluggable GEM↔dataset diff), `sweep.md` (Country Sweep — the research engine),
  `discovery.md`, `update.md` (targeted fixes), `qc.md` (QC + handoff packet),
  `lean_pass.md` (token-budgeted sweep mode),
  `wiki_pages.md` (gem.wiki pages for new pipelines; the prep for data-team page generation is `wiki/`),
  `annual_update.md` (campaign recipe).
- **Workflow recipes** (commands, in order): `docs/workflows.md`.
- **Liquids (oil/NGL) guidance**: `docs/liquids/README.md` — terminology, source leads and the US update plan; gas-specific rules elsewhere do not apply to GOIT.
- **Reference**: `docs/reference/` — `gem_schema.md`, `controlled_vocab.md`,
  `confidence_tiers.md`, `workbook_conventions.md`, `route_conventions.md`,
  `source_roster.md`, `owner_style.md` (how owner names are written), `notes_style.md` (how notes are written); plus `docs/country_notes/`.
- **Reference-dataset registry**: `sources/` — one `manifest.yml` (+ optional
  `adapter.py`) per scraped dataset; GulfPub + OpenStreetMap today. How to add one:
  `sources/README.md`.
- **Scripts**: `scripts/` (engine + helpers).
- **Batches** (scope-first): `batches/<country-slug>-<commodity>/` holds
  `staging/<mode[-qualifier]>/` (staged JSON — the canonical pending-state; recon
  inputs are `staging/recon-<source>-<date>/`), `deliverables/` (current
  workbooks), `archive/` (applied/superseded — lifecycle is by move). Whole-tree
  lookup: `batches/INDEX.md`, regenerated via
  `python scripts/staged_summary.py --index` — never hand-edited.
- **Research backlog** (unfinished/ongoing threads): `docs/research_backlog.md`.
- **Session memos** (triage memos, escalation writeups): `notes/`.
- **Archived docs**: `docs/archive/` — `PROJECT_SETUP_AND_CONTEXT.md` (pre-migration
  snapshot; its pending list is stale — this file + country notes are authoritative) and
  `GOIT_Pipeline_Research_Workflow.md` (the original 4-phase methodology, superseded).

---

## STANDING RULES — do not violate

1. **Never cite GEM as a source.** No gem.wiki, globalenergymonitor.org, or any GEM
   surface in `[ref]` columns or outputs unless Baird explicitly says to. The goal
   is to surface what *other*, independent sources exist.
2. **Never fabricate source URLs.** If a URL can't be verified, describe the source
   precisely in `ResearcherNotes` and flag inferred/presumed. Inferred status change
   → `ShelvedCancelledType = inferred`, and the ref is the NEWEST dated independent source on the
   project (Baird 2026-10-16): the last evidence the project was alive IS the proof for a dormancy
   inference, so a `stale` status line carries that URL (verified, name-matched) in `Status [ref]`
   and the `Shelved`/`Cancelled [ref]` beside the year. Never a made-up URL; if no dated source
   exists at all, say so and the line stays low. **EVERY suggested shelved-inferred or cancelled-inferred
   also carries its year (Baird 2026-10-16):** `ShelvedYear` / `CancelledYear` is staged in the same record
   as `ShelvedCancelledType = inferred`, set to the year the dormancy rule takes effect: the year of that newest dated source PLUS the quiet period
   (+2 for shelved, +4 for cancelled; Baird 2026-10-20, P3972: news last seen in 2023 means shelved in 2025,
   not 2023), or the on-hold date the source itself gives, with the source date and the arithmetic named in the note.
   If that year is still in the future the rule is not met yet and no inference is staged. A year is never left for later and
   never skipped as "fabricated precision"; if the sheet cell already holds a year, the record keeps it.
   Merge fills a missing one, and corrects one equal to the source year, from `evidence_date` + the quiet period (`merge_qc.status_qc`; `scripts/fix_dormancy_years.py` re-dates already staged work); `audit_shard.py` flags a record
   with neither.
3. **Don't defend wrong findings.** Baird challenges data points actively.
   Acknowledge errors, revise on evidence, regenerate outputs.
4. **One fully validated ref is SUFFICIENT; 2+ independent sources are PREFERRED**
   (Baird 2026-09-30 — relaxed from the old near-requirement for time and efficiency).
   For any data point (status, capacity, length, diameter, ownership, FID, dates,
   locations, route), a single ref that passes EVERY validation check closes the unit:
   it clears `url_verifier` (http(s), not GEM, not banned — also after redirects — not a
   Save-Page-Now/search/index page, loads, text readable), it NAMES this pipeline
   (`name_found`, corollary a), it STATES the value (within rounding; unit equivalence and
   status-by-inference count), and it is a segment-level figure, not a system aggregate.
   Take a second independent source when it is cheap — the document already open, or one
   quick search — it sets the `independent` flag; but it is no longer owed and is never
   a reason to hold a unit open. **But a lone ref that fails a check is not the end of the search:** a single ref that FAILS one of the three core checks (it loads, it names this pipeline, it states the value) owes one bounded search for an alternate ref that passes all three (Baird 2026-10-09): one or two quick searches plus the documents already open, never a big spend. Found: the passing ref closes the unit at high, and the partial ref stays beside it when the two mostly agree (drop a proposed partial ref that contradicts the value; an existing one is never removed). Not found: keep the partial ref at its capped tier and say in a short note what was searched. **Tier/colour:** one validated ref → high (green) —
   `merge_qc.validated_tier` promotes a `medium` whose ref loaded and names the pipeline;
   **a STATUS CHANGE stays green only on 2+ independent publishers** (single-source change →
   medium/yellow, `STATUS_CHANGE_MIN_PUBLISHERS`); weak/partial/conflicting → low; none
   verifiable → inferred/presumed. A scraped Tier-2 dataset still never reaches green alone. The same wire story
   republished, multiple outlets tracing to one original, and anything citing GEM
   do NOT count as a second. Record the tier + sources in `ResearcherNotes`. Detail:
   `docs/reference/confidence_tiers.md` (the validation checklist lives there). **Five corollaries from researcher feedback
   (a)–(d) MZ 2026-09-03 on Jiangxi v2, (e) Baird 2026-09-09 on US gas — all encoded in the
   Sweep SOP + `sweep_gates.py`:**
   (a) a ref must NAME the pipeline (`url_verifier … name=`, `name_found`; a page about one
   terminus or the parent trunk is not a ref for the "A–B" row); (b) every document opened is
   read to exhaustion for EVERY column and sibling row (one approval notice sources
   Length/Diameter/Cost/Construction/Start at once); (c) blank values are OWED units
   (`build_ref_worklist.py --owe-fills` → `MISSING_VALUE`), not skipped; (d) *superseded
   2026-09-30:* a second source is preferred, not owed, and a single validated ref needs no
   what-was-searched note — but a ref failing any validation check is no ref at all;
   (e) **AN UNCITED VALUE IS OWED A REF EXACTLY AS A BLANK IS OWED A VALUE, AND CONFIRMING
   IT IS AN OUTPUT, NOT A NO-OP.** A `MISSING_REF` unit (value on the sheet, `[ref]` cell
   empty) ends as a record carrying the ref that states the value — `class_out="REFS_ADDED"`
   with the SAME value when sources agree — or an `UNRESOLVED` saying what was searched.
   "Confirmed as recorded" in a summary and nowhere machine-readable is the same as never
   checking it. **Precise value over rounding (Baird 2026-09-30):** when 2+ independent
   validated refs agree on one precise figure and the sheet's uncited value differs (842 vs
   two refs at 845 km, 139.00 vs two at 139.5 mi), PROPOSE THE REFS' FIGURE — stage the unit as
   a value change (`class_in="FILL"`, `values` = the refs' figure, both refs, the old value in
   `researcher_notes`), never "within rounding, sheet stays". Only when no two refs agree on
   one figure (a single ref, refs that disagree among themselves, a ref that only rounds or
   converts a unit, a nominal-vs-outer diameter designation such as DN1200/1220 mm or
   32 in/813 mm) does a source agreeing within rounding (51.97 mi + 0.5 mi vs a recorded 52)
   count as a ref for the SHEET's value, at medium/high with the discrepancy noted. A ref
   that states the sheet's value exactly always stands. `UNRESOLVED` means nothing was found,
   never that something slightly different was found. Enforced by
   `scripts/check_shard_coverage.py` (per shard, blocking, before a subagent finishes) and
   `sweep_gates.py` gate L (per store, at delivery).
   **A value the current ref (or another validated source) already confirms stays (Baird 2026-10-20, P0750):** never stage a replacement or a new value for it. Add the confirming ref where one is missing, and change a value only when it is EXTREMELY wrong or its ref is truly untrustworthy. A ref that supports only part of a multi-value cell (isans states 1220 of "500, 530, 1220") means look for refs for the other parts, not rewrite the cell.
5. **Banned sources: abarrelfull** (`abarrelfull.wikidot.com`, `abarrelfull.co.uk`), **theodora.com**, and **yingdodo.com** (小柱工程, a construction-leads database — added 2026-09-10; the page it serves for Jiangxi is an explicit marketing sample, `项目样例…仅表示内容格式`, with no attribution). All tertiary aggregators; `url_verifier` rejects all three.
   Never use them as a reference, ever — not even alongside corroborating sources, not
   in any output, note, or lane (Baird directive 2026-07-17, all GEM researcher
   projects). If it's the only place a value appears, treat the value as unsourced;
   chase whatever primary source it footnotes and cite that. **A banned host can arrive
   via GEM's own gem.wiki citation list** (yingdodo is on it for 27 Jiangxi PIDs), so the
   ban is enforced in `url_verifier.BLOCKLIST_HOSTS` — which `harvest_wiki_citations.py`,
   `merge_qc.py` and `sweep_gates.py` all import, so it blocks at harvest, at merge, and
   at the delivery gate rather than relying on each agent to recognize the site.
6. **Every suggested new row carries a `Status`, always (Baird 2026-10-20).** It is one of the most crucial fields; P8094 was appended to the sheet with none. Stage a controlled-vocabulary `Status` plus its `Status [ref]` on every `new_row`. If the evidence does not settle the status, do not guess and do not leave it blank: ask Baird to look, with what the sources say and the statuses in play, and hold the candidate out of `staged_new.json` until he answers. Enforced by `check_discovery_staged.py` and `append_new_rows.py` (both block a blank status); detail in `docs/sops/discovery.md` step 5.

---

## Live data access (the only correct way)

Backend Google Sheet `1foPLE6K-uqFlaYgLPAUxzeXfDO5wOOqE7tibNHeqTek`. Pull via
`./scripts/refresh_csvs.sh` — **always use the script, don't hand-roll a curl.**

**AUTHENTICATED ACCESS IS THE ONLY PATH — for this sheet and for every other work
shared-drive / Google Docs-Sheets-Slides object.** Baird is deliberately withdrawing
anonymous link access, so reach for the `gws` CLI (`gws-gem`, read-only, the default) first, never the Google Drive MCP
connector and never a public export URL, and never treat auth as a fallback.
The anonymous CSV export died 2026-07-29 (401 on every tab; the sheet lives in shared drive
`0AFOra93TfZAeUk9PVA`) and has been removed from the script — don't re-add it. `refresh_csvs.sh`
is now a thin wrapper around the shared pull engine in **`../gem-db-ops`** (as of 2026-08-11):
it calls `gem-db-ops/goit/pull.py --with-owners` and `gem-db-ops/ggit/pull.py`, which read each
tab through Sheets `values.get` in `gem-db-ops/gem_sheets.py`, reproducing the export's
byte-shape (verified identical on the Oil/NGL tab against the 2026-08-11 snapshot; headers and
row counts identical on all three tabs). The local reader `scripts/_sheets_pull.py` is **gone** —
don't re-create it; fix `gem-db-ops` instead so every consumer repo gets the fix. Override the
sibling path with `GEM_DB_OPS_REPO` if the checkout isn't beside this repo. Each pull also drops
a gitignored `<snapshot>.colmap.json` (re-derive with `python3 ../gem-db-ops/gem_colmap.py <csv>
--tracker goit|ggit`).
If it fails on auth, ask Baird to run `gws-gem auth login` (needs a browser) — don't try it
headlessly. Writes still require per-edit authorization and `gws-gem-write` (see Hard
requirements). Tabs: Oil/NGL (110 cols, GID 456134080), Gas (134 cols, GID 1020144097),
Pipeline operators/owners (44 cols, GID 1489950650) — the script pulls all three.

**Header is at CSV row index 2 for the two tracker tabs**: `pd.read_csv(path, header=2, low_memory=False)`.
**The operators/owners tab's header is at row index 1** (`header=1`) — row 0 is a filter-view banner.
For a multi-tab spreadsheet, use Sheets `values.get` per tab through `gws-gem`; the Drive MCP connector
is not used (its `download_file_content` is first tab only, `read_file_content` is lossy). Schema gotchas
(multi-value diameter, buffer rows,
`SheetRow = CSV index + 4`, `[ref]` pairing, segment-vs-network granularity):
`docs/reference/gem_schema.md`.

### Fetching gem.wiki needs a specific User-Agent
`harvest_wiki_citations.py` and `wiki_alignment.py` *visit* gem.wiki (never cite it, standing rule 1). The gem.wiki zone ran Cloudflare **Under Attack Mode** 2026-08-07 to about 08-11, and the sanctioned way through was a User-Agent carrying a token GEM's infra admin recognizes. UAM was off from 2026-08-11. A zone-wide challenge came back 2026-11-16 during a 166-page `generate_pages.py --save` run; the zone was open to the token again by 2026-12-22, and reading wiki pages for research is fine (Baird 2026-12-23). **Never edit wiki pages in bulk without checking with Baird first (Baird 2026-12-23).** The token stays the identity the admin knows in the firewall logs. It is a credential and is never committed: `url_verifier.WIKI_UA` reads it from the `GEMWIKI_USER_AGENT` env var (ask Baird for the value). If gem.wiki fetches start 403ing `cf-mitigated: challenge`, check that the variable is set.
- `oil-gas-data-ops/gem-wiki/gemwiki.py` reads the same variable, so both repos present as one client in GEM's firewall logs.
- Do **not** use `WIKI_UA` for external sites — they need the browser-ish `_UA`, and
  the token means nothing off GEM's zone.
- GEM's infra admin asked for ~5 req/sec against gem.wiki (part of the standing
  arrangement, not a UAM-era measure). `_MIN_INTERVAL` (1.0s) is already stricter,
  so the existing pauses comply — but the two repos share one identity, so don't
  run wiki-fetching passes in both at the same time.
- Full writeup, including the account's actual rights: that repo's
  `gem-wiki/README.md` → Auth and the Cloudflare section.
- **Saving a gem.wiki page goes through `scripts/wiki_save.py`, never `gemwiki.edit_page` directly (Baird 2026-11-06).** A page saved through the API is cached without the Google Maps script and its map shows "Your browser is not compatible with Google Maps v3"; `wiki_save.save()` edits, purges and checks the render, and the PreToolUse hook `.claude/hooks/guard-wiki-save.py` blocks a hand-rolled save. Repair: `python scripts/wiki_save.py --check --since <date> --purge`. **This repo edits pipeline wiki pages and nothing else (Baird 2026-11-10):** no category, template, help or other-tracker page, even to fix something a pipeline page shows; `wiki_save.save()` refuses any title the GOIT/GGIT snapshots don't name (Wiki cell, PipelineName, network columns), except the pipeline pages' own two stylesheets. A wiki-wide fix gets reported, not made. Every save also upserts the page's row in the backend sheet's `Wiki overhaul (Nov 2026)` tab (`scripts/wiki_log.py`; standing permission for that tab only, Baird 2026-11-09). Detail: `docs/sops/wiki_pages.md`.

---

## Workflow router

Read the relevant `docs/workflows.md` section + SOP before starting a batch.

| Workflow | Trigger phrases | Recipe + rules |
|---|---|---|
| **Triage** (plan the batch; memo, no xlsx) | "what should we work on", "what's stale", "where are the gaps" | `workflows.md` §1 + Triage SOP |
| **Reconcile vs a scraped dataset** (per-source diff) | "reconcile gulfpub for <country>", "gulfpub diff", "compare GEM to <dataset>", "run reconciliation for <scope>" | `workflows.md` §2 + Reconciliation SOP |
| **Country Sweep** (THE research engine — legs `refs` / `fills` / `validity` / `status-review` / `routes` / `recon` (gulfpub; osm paused 2026-10-02); presets `refs-only`, `deep`, `in-dev`) | "ref sweep for <country>", "deep sweep <country>", "go deep on <country>", "re-verify refs", "in-dev status sweep", "check the in-dev segments in <country>" | `workflows.md` §3 + Sweep SOP (`docs/sops/sweep.md`) |
| **Discover new pipelines** | "find new pipelines in <country>", "discovery run", "what's missing in <country>" | `workflows.md` §4 + Discovery SOP |
| **Update** (targeted fixes to named rows/questions) | "update <these pipelines>", "fix P0544's status", "resolve the recon disagreements", "apply the QC fixes" | `workflows.md` §5 + Update SOP |
| **Handoff packet** (assembly + delivery — QC legs + ALL pending staged work for the scope, two workbooks: actions + evidence) | "handoff packet for <country>", "qc packet for <country>", "wiki alignment qc", "route integrity for <country>", "assemble everything for <country>", "should we even be tracking these" | `workflows.md` §6 + QC SOP |
| **Review a batch's decisions** (review app: decide staged lines/items, then rebuild the workbook from the clicks; every decision — artifact page, loopback server, or a chat via `ledger.py decide` — lands in the store spreadsheet's `log` tab first (`review_app/ledger.py`), the sidecars mirror it; The claude.ai artifact is the main surface (parked 2026-10-09: the Google web app): `build_all.py` builds and checks the page, the Artifact tool publishes it from the work profile, `import_log.py` brings decisions made offline back through the ledger. Route lines draw a map (candidate beside the routes-repo route when they differ), show already-added routes, and carry the provenance and source map pictures, uploaded as artifact assets (`map_assets.py`, `review_app/README.md` → "Route cards and map pictures"). **Sheet-vs-wiki diffs are NOT review-app items** (Baird 2026-10-02: the wiki will be updated automatically and is expected to drift; the sheet is what must be accurate) — they stay in the handoff workbooks only; the wiki is read to harvest its outbound citations as candidate refs, never cited) | "review the batch", "start the review app", "decide the <country> lines", "accept P1234's fill", "rebuild the actions workbook from the decisions", "publish the review app", "pull the decisions", "push the accepts", "share the review app as an artifact", "import the artifact decisions" | `review_app/README.md` (→ "Decisions" for the ledger, "Artifact version" for `build_static.py` / `import_log.py`, parked "Google version" for `publish.py` / `pull.py` / `gas_push.py` / deploy) + `docs/plans/2026-09-30_review-app.md`; `workflows.md` §6 step 6 |
| **Annual update packet** (campaign recipe = §3 in-dev + §4 + §6) | "annual update for <country>", "country packet", "run the <campaign> packet for <country>" | `workflows.md` §7 + Annual Update SOP; roster in `campaigns/` |
| **Route creation** (candidate route geometry via a source ladder → staged `<PID>.geojson` for a human routes-repo PR, or the per-batch-authorized §8 step 6 apply) | "create a route for P1234", "draw routes for <country>", "route creation run", "digitize the <name> route", "apply the route candidates" | `workflows.md` §8 + Route Creation SOP (`docs/sops/route_creation.md`) |
| **Full country pass** (composite: operating deep sweep + in-dev + cancelled review + redundancy adjudication + every recon + handoff — one run dir each) | "full pass on <country>", "sweep everything in <country>", "go all the way on <country>" | `workflows.md` §9 (chains §2/§3/§6) |

Routing notes:
- **Ask about the review-app batch at every delivery**: `review_app/scopes.py check` exit 3 →
  ask Baird "Add <Country> <commodity> to the review app? Y / n / later" and `scopes.py set` the
  answer (`workflows.md`, "Review-app batch"). `python review_app/server.py` with no `--country`
  serves the included countries and hides ones with nothing left to decide.
- **Auto-accept clean high lines (Baird 2026-10-20):** `review_app/clean_accepts.py --column-only` then `ledger.py decide --records … --reviewer CB` — a high fill/ref/owners-tab line whose refs re-open (`ref_recheck`) and pass their checks, with no open concern on its own columns, is accepted as CB (changes and clears included); status changes, new rows and routes stay held. Accepting never writes the sheet: `push.py` still asks per run.
- **Several sessions share this checkout and the live surfaces (Baird 2026-10-18).** The writes are
  conflict-safe by construction (`ledger.py` appends to the store and reads its ids back; `push.py`
  re-reads every cell and aborts on a change; `--mark-published` refuses a page whose inputs moved;
  the Artifact tool refuses a publish from a conversation that has not seen the live version), so the
  rules are about not racing: (1) **one publisher at a time** — `build_all.py` takes
  `work/.review_publish.lock` and exits 3 while another session holds it; never `--force-lock` a
  live lock without asking, and never republish a page the hooks say another session is rebuilding;
  (2) **the session that changed a page's inputs republishes it**, in the same turn, and a page stale
  from elsewhere is left to the session that made it stale; (3) **pull the snapshot once, early, from
  one session** — a pull changes the newest-snapshot input and makes every page stale for every
  session, so a mid-day `refresh_csvs.sh` owes the republish; (4) **commit by explicit paths only**
  (`git add <files>` / `git commit -- <files>`), never `git commit -a` or `git add -A`, because the
  other sessions' uncommitted work is in the same tree; (5) keep sessions on different batch dirs,
  and in one session per batch dir.
- **The handoff actions workbook honours `--decisions`** (`build_ref_workbook.py … --decisions`):
  person clicks only — accepted lines on the paste surfaces, rejects/suggests off the change
  lists (QC SOP → handoff contract). Review app decisions never write the sheet or routes repo.
- **A reference route is presumptively REAL pipe** — an unmatched OSM/GulfPub trace is
  either geometry GEM is missing or a pipeline GEM is missing, never noise to filter.
  Triage by `disposition`, never as one undifferentiated "Addition" pile:
  `ROUTE_FOR_EXISTING` (candidate geometry for a routeless GEM row → human routes-repo
  PR, never auto-replaced), `FRAGMENT_OF_EXISTING`, `NEAR_MISS` (adjudicate by hand),
  `DISCOVERY_CANDIDATE` — and even then **match it to an existing GEM pipeline under
  another name first** (→ `OtherEnglishNames`); only genuine misses go to Discovery.
  A `partial` coverage label = corroborates LOCATION only, not length/capacity/extent.
- **A null or thin recon run is a claim about the matcher until you read its health
  line.** `reconcile.py` emits `MATCH_QUALITY` when the name and geometry axes are both
  mostly dead (unnamed reference features × routeless GEM rows). Fix it with the
  per-dataset `geoarea_weight` override in the source manifest — never by lowering a
  threshold, and never by retuning a shared source-level block (that moves committed
  runs in other countries).
- A scraped dataset is **one source in a conflict, never automatically
  authoritative** — value disagreements route to Update's normal source-search.
- **Sweep vs full pass vs Update:** Update is *targeted* (named rows, specific
  questions); a Country Sweep is one scoped pass with selected legs; a **full pass
  (§9)** is the composite of several sweeps + every recon + the handoff, each in its
  own run dir — don't try to run it as one sweep.
  Anything whole-country / "re-verify everything" is a Country Sweep with the
  right legs. The sweep's `refs` leg researches & stages refs across all
  rows×ref-cells (one validated ref per unit, a second preferred); both share one ref-pair model
  (`scripts/ref_pairs.py`). **Every research leg opens EVERY citation harvested from the row's
  gem.wiki page first, in addition to open-web search** (Baird 2026-10-17, P1451), escalating a
  blocked one through `fetch.py` and the Wayback CDX index; each lands in the shard's
  `wiki_citations_read`, and `check_shard_coverage.py` blocks until all are accounted for. The
  harvest keeps the wiki bullet each footnote supports, `attribute_wiki.py` maps it to the ref cell,
  and `wiki_prepass.py` pre-screens every URL (Baird 2026-10-17, P0765: the wiki's cost citation
  stated the value and the sweep still closed the unit from a weaker source). A scope already swept
  gets a **wiki-citation recovery pass** (`wiki_prepass.py --write-worklist` +
  `build_deepsweep_args.py --lean --wiki-only`): harvested citations only, no open-web search.
- **Lean pass = the token-budgeted deep/in-dev sweep** (`docs/sops/lean_pass.md`; "lean pass",
  "save tokens", "cheaper sweep"): agents work only uncited values + refs the script could not
  clear + one status/validity record per row, in family groups with a ≤20 k brief; blank-value
  fills (and value reads on non-numeric cleared refs) are DEFERRED into `deferred_units.json` — rule 4(c) debt recorded for a
  later fills pass, never silently skipped. One batch per session.
- QC/handoff legs never edit: they detect and route ("QC detects, Update fixes").
  The tracker-wide mechanical audit ("rebuild the QC workbook", "data-health
  audit" → `build_qc_workbook.py`) is a standalone artifact — see the note in
  `workflows.md` §6 + QC SOP.
- **Route/geometry `[ref]` cells are out of scope** for the refs leg (geometry →
  routes repo, not media URLs) — but the `routes` leg may *suggest routes*
  (corridor + sourced endpoints → `<Cmdty>_RouteSuggestions`, candidates for a
  human routes-repo PR) for `RouteAccuracy`-weak rows; never auto-replace, never
  fabricate coords.
- Sweep deliverables lead with a `<Cmdty>_Backend` tab — a **1:1 mirror of the FULL
  tracker backend** (every column in sheet order, current values prefilled, overlays
  tier-colored only on touched cells — proposed refs AND every recommended edit,
  i.e. corroborated fills + status-review change/stale verdicts — leading `SheetRow`
  locator). The handoff packet
  is TWO files: `…-actions.xlsx` (only suggested changes + open issues; its
  `<Cmdty>_AllFillsBackend` is THE one paste surface — ALL fills AND paste-ready refs,
  carried + own, unified in that full backend layout but with NO leading `SheetRow`
  locator, so every column aligns 1:1 with the sheet for copy-paste; a tier-colored
  value cell = a proposed value, a colored `[ref]` with an untinted value = ref-only
  work) and
  `…-evidence.xlsx` (audit trail: confirmed/known-staged/info rows + per-fill/per-ref
  detail). Either way,
  **don't paste the computed/formula columns back over the live formulas**.
  **Owner/operator refs** live on the separate ProjectID-keyed "Pipeline
  operators/owners" tab (GID 1489950650) — the worklist joins it and stages
  `Operator [ref]`/`Owner [ref]` onto a dedicated `<Cmdty>_OperatorsOwners` tab
  (`[ref]` precedes its values there).

---

## Reconciliation is pluggable (the one big difference from LNG)

The LNG-terminals project diffs one canonical PDF (GIIGNL) via a hard-coded
extractor. Pipelines have **no canonical reference**. Each scraped route database is
registered under `sources/<name>/` as a declarative `manifest.yml` (column maps,
units, status map, geometry source, `source_tier`) + an optional `adapter.py` for
custom parsing. `ingest.py` normalizes any source into one **canonical schema**
(`sources/_schema/canonical_record.md`); `match.py` + `route_compare.py` +
`reconcile.py` then run the **same** hybrid (name + attribute + route-geometry)
diff. **Adding a dataset is config, not engine code** — drop a new manifest and run
`reconcile.py --source <name>`.

---

## Hard requirements (override anything below)

- **Never modify the routes repo without explicit per-batch authorization.** Batch
  output is a staging xlsx + staged JSON; by default the user applies edits manually.
  When Baird authorizes a §8 apply for a specific batch, follow `workflows.md` §8
  step 6 exactly: the routes repo's own `qc_routes.py` gate → branch → `merge
  --no-ff` → push, then the sheet route columns via
  `scripts/apply_route_candidates.py` (plan → review → `--apply`).
  **CARDINAL RULE (Baird 2026-07-30): the routes repo and the backend sheet must
  stay in sync** — the two halves of a §8 apply are one unit. Never merge routes
  into `GOIT-GGIT-pipeline-routes` without applying the matching sheet route
  columns in the same batch (a QC-excluded PID is excluded from BOTH halves).
  **THREE-WAY SYNC (Baird 2026-07-31): `RouteType`, `RouteAccuracy`, and the routes
  repo must ALWAYS agree** — one fact stated three ways, never three separate
  judgments. A merged geojson ⇒ `RouteType = 'Mapped route (at any accuracy)'`,
  every time: "at any accuracy" is literal, so `very low (straight
  line/schematic)` is still mapped, and it overrides a stale `Unavailable (cannot
  find route)`. Moving `RouteAccuracy` off `no route` **without** moving
  `RouteType` is a defect, not a partial apply — never ship one without the other.
  Conversely never set `Mapped` for a PID whose geometry didn't merge.
  `apply_route_candidates.py` writes both columns in one batch and refuses any PID
  without a non-empty geojson in the routes repo; verify with
  `python scripts/audit_route_sync.py` after EVERY apply (findings A–D; A = this
  defect). Repair old rows with `--backfill-route-type`. Full table:
  `docs/sops/route_creation.md` → "The three-way sync rule".
  **The live GEM Sheet is writable only on explicit
  authorization** — Baird asks for the edit, or the agent asks permission and gets a
  yes, *for that specific edit*. Approval never carries to the next task. Never write
  the sheet to "apply" a batch: batches go through the deliverable, always — with ONE
  exception (Baird 2026-09-30): a review-app push of *clicked accepts* is the mechanical
  pre-verified write, authorized per push run (`python review_app/push.py` plans, `--apply PLAN`
  writes; built 2026-10-01, first run 48 cells; `docs/plans/2026-09-30_review-app.md` §5). Its
  cell text is additive (below); a clicked accept IS the authorization for the cell edit it shows (fill, change or clear — a differing value is overwritten, no per-line flag; Baird 2026-10-01),
  and a line whose backend cells changed since it was decided is STALE and skipped unless
  `--include-stale`. **`push.py` is the ONLY route from an accepted suggestion to the sheet** —
  a decision I make in a chat is recorded with `python review_app/ledger.py decide --key K
  --decision accept` and then goes through the same plan → ask → `--apply`, never a direct write.
  **STANDING AUTHORIZATION (Baird 2026-10-01): appending rows to the `log` tab of the review-app
  store spreadsheet (`review_app/google.json: store_sheet_id`) via `review_app/ledger.py` under
  `gws-gem-write`** — it is the single source of truth every decision path writes first
  (`review_app/README.md` → Decisions), so no per-write ask; this covers that one tab, append-only,
  and nothing else in Drive. An
  authorized write must be **mechanical and pre-verified** (a fix whose correctness is
  established before writing, not a research judgment applied live), and must:
  (1) read the target range with `valueRenderOption: FORMULA` first and abort on any
  formula cell; (2) write a before/after backup CSV to `notes/` and commit it;
  (3) use `valueInputOption: RAW` and cell-scoped ranges, never whole rows/columns;
  (4) re-read afterwards and verify against the plan. Use `gws-gem-write`
  (`gws-gem` is read-only and stays the default).
- **Every sheet write that touches a specific row also updates that row's `Researcher` and
  `LastUpdated` cells (Baird 2026-10-02): `Researcher` = `CB`, REPLACING the old value (never
  appended), `LastUpdated` = today as a date serial (RAW integer keeps the date format). Both the Gas
  and the Pipeline operators/owners tabs have the columns. `push.py` does it for every row it writes
  (`stamp_cells`); any one-off write must too. **Exception (Baird 2026-10-05): a style-only write**
  (an Owner<N>/Operator re-spelling with no research behind it) **updates `LastUpdated` only** and
  leaves `Researcher` with the person who did the ownership research; `push.py` applies it to a row
  whose every written line carries the `style_only` marker (the owner-style update store sets it). The 2026-10-02 US gas push (1,470 cells, 121 PIDs)
  predates this and was backfilled the same day (`push.py --stamp-from <push backup csv>`, 430 cells).
- **`RouteCreator` is SET to `CB`, never appended (Baird 2026-10-15).** Never tack `CB` onto the original creator's initials (`IM; CB` is wrong); replace the cell with `CB`. `apply_route_candidates.py` does this on every apply, and the prior creator survives in the `notes/` backup CSV. P7814 was fixed the same day.
- **Pull a fresh GEM CSV at the start of every batch**; re-derive the column map
  from the fresh header (schema drifts; don't hard-code offsets).
- **Every URL passes `scripts/url_verifier.py` before going in the xlsx** — even
  URLs that worked in prior batches. Reject GEM URLs.
  A bot wall (Cloudflare, AWS WAF, Imperva) is not a verdict: the verifier falls back to
  `scripts/fetch.py` (curl → `curl_cffi` TLS impersonation → real-Chrome clearance cookie via
  `scripts/cf_clearance.py`; byte-identical with the two LNG repos, state in gitignored `work/`),
  and `python scripts/fetch.py <url> --head 2000` is the ad-hoc route. **Never set
  `LNGCT_NO_BROWSER=1`** (Baird 2026-10-19): it skips the Chrome rung, so bot-walled hosts read as blocked when they are
  readable. It is not a way to quiet an unattended run, and no agent prompt, script or doc command sets it. A 200 that is only a JavaScript app shell is
  `js_shell` → `REF_BLOCKED`, never `REF_UNSUPPORTED` (2026-10-01; oilandgaswatch.org pages are
  read through the site's data API instead — Sweep SOP, "JavaScript application shells").
  **A shard's own `verifications` are never trusted (Baird 2026-10-17, P0753):** the R2 shard wrote
  `status: 200` for six nord-stream.com pages that return 404, and ten of them reached the sheet.
  `scripts/ref_recheck.py` re-opens every proposed ref itself (week-long cache); `check_shard_coverage.py`
  blocks a 404/410 proposed ref and `review_app/push.py` skips a line that would write one. Cite the URL you
  actually read: a page read only as a Wayback copy is cited as that copy. One dead link on a host means
  checking every link on that host, staged and on the sheet. Habits: Sweep SOP → "Verifier false-positives".
- **`[ref]` cells are ADDITIVE (Baird 2026-10-01).** A proposed ref is appended to the cell's
  existing URLs; it never replaces one — not even when the existing ref doesn't name the pipeline
  (sudact.ru on P0734 stays) or a validity note calls it "superseded". Only a page confirmed
  deleted (404/410) may drop out. A weak existing ref is flagged in `ResearcherNotes`, never removed
  by a staged proposal; removing one is a separate, explicit call. `review_app/push.py` implements
  this (live cell text kept verbatim + missing URLs appended).
  **Additive ONLY while the value they support stays the same (Baird 2026-10-01):** a value that is
  CLEARED takes its `[ref]` with it (unless the cell's cluster keeps a value), and a staged clear proposes no URL, and the URLs that justify it go in its `researcher_notes` as evidence (Baird 2026-12-21, P2566 MoGas: an empty cell carries no ref; `check_shard_coverage.py` blocks a clear with `proposed_refs`), and a value CHANGED to a
  different one has its `[ref]` replaced by the proposed refs (the old ones supported the old value;
  no proposed ref = the change is not pushed). `push.py` does both (`ref_write`).
- **Never propose REMOVING an existing ref (Baird 2026-10-02).** If a recorded ref cannot be loaded
  or read, or does not state the value, and no other ref backs the SAME value, the value and the
  ref both stay and the unit is logged as a concern (`REF_UNSUPPORTED` / `REF_BLOCKED` / `DEAD_LINK`
  with no `proposed_refs`) for a person to open and check. A different ref for the same value is a
  minor change (a ref added). Refs for a NEW value are a major change (the value changes and the
  new refs replace the old). The review app shows the first case as a concern item, never a
  decision line.
- **Never delete a once-working ref over an access failure.** Geo-blocks, anti-bot
  403s/WAFs, and timeouts are not deletions — only a page confirmed deleted (HTTP
  404/410) may drop out of a `[ref]` cell. A blocked origin gets its Wayback snapshot
  *added* alongside, never swapped in (`_annotate_kept_refs` in
  `build_ref_workbook.py` enforces this in workbook builds).
- **Never auto-apply a reference value.** A reconciliation finding is a *candidate*
  for Update, not an applied edit. A single Tier-2 dataset never reaches green alone.
- **A `ResearcherNotes` cell can document a deliberate GEM divergence** — flag the
  delta but defer the recommendation (verify, don't overwrite).
- **No orphan `[ref]` cells** — never fill a `[ref]` without a paired data value,
  or leave a researched value without a `[ref]`.
- **Length and capacity are staged in the ORIGINAL units the source states (Baird 2026-10-02).** A source that says 1,750 miles is staged as `LengthKnown = 1750`, `LengthKnownUnits = mi`; 105.12 million m3/day stays `105.12` + `mill.Sm3/day`. Never convert to the sheet's current unit (no mi to km, no per-day to per-year, no bcf to MMcf to bcm), and change the units cell along with the number when they differ. The sheet already carries `mi`, `km`, `MMcf/d`, `bcm/y`, `MMSCMD`, `mill.Sm3/day`, `Dth/d` and more, and its km column and `CapacityBcm/y` are computed from them. A conversion is allowed only as a note ("1,750 mi, about 2,816 km"), never as the staged value. Enforced by `scripts/check_shard_coverage.py` (blocks a record whose notes show a conversion into km, or a numeric units cell) and stated in the sweep brief and both workflow prompts.
  **Converted-to-km lengths go BACK to miles (Baird 2026-10-09).** Many existing `LengthKnown` values were recorded in km (or converted to km) although the references cite miles. When a validated ref states the length in miles and the sheet carries a km conversion of it, stage a change back to the ref's figure and `mi` (`LengthKnown = 1750`, `LengthKnownUnits = mi`), with the old km value and the reason in `researcher_notes`. This is a units restoration, not a research disagreement, so it needs no second ref and the old km figure is not a competing value. A ref that states km stays km. **Two limits (Baird 2026-10-09):** a unit with no proposed URL is never staged (no URL, no suggested value), and a pipeline shared with another country (Canada-US and the like) keeps km, since the km figure is the other country's. The review app also shows any value change with no proposed URL as low and held, and tints every proposed cell by the line's confidence, never by change type.
- **Costs are staged in full units of the currency (Baird 2026-10-02).** `SegmentCost` / `ProjectLevelCost` carry the whole number (`5100000000`, not `5100`); `*CostUnits` stays the bare code (`USD`). Read the source's column header before copying a figure: every EIA pipeline-projects workbook says `Cost (millions)`, so 5,100 there is $5.1 billion. The same goes for "$1.6 billion" or "0.1 billion" in a press release. P0155 and 33 other staged costs were staged unscaled and fixed 2026-10-02. Enforced by `scripts/check_shard_coverage.py` (blocks a USD or unit-less cost under 100,000).
- **Month and percent cells hold NUMBERS, never text (Baird 2026-10-08).** Every `*Month` column (`ProposalMonth`, `ConstructionMonth`, `StartMonth1`, `StartYear2Month`, ...) takes the integer 1-12, never `July`, `Mar` or the string `"11"`; every `Owner<N>%` cell takes a fraction (`0.75`), never the string `"75.00%"`. **But STAGED owner shares look the way the sheet shows them (Baird 2026-11-07): `"100.00%"`, `"75.00%"`, `"1.00%"`, never `1`, `1.0` or `"100"`** (`check_shard_coverage.py` blocks a bare number); `push.py` turns them into the fraction on the way in. A RAW write of either lands as text that the date and percentage formulas cannot read. `review_app/push.py` coerces both on the way in (`coerce`, `month_number`), `scripts/check_shard_coverage.py` blocks a staged month name, and `scripts/scrub_staged_months.py` rewrites month names already sitting in staged JSON (re-run it if a shard writes one; the review app and `build_ref_workbook.py` also scrub on load, 2026-10-14), `scripts/fix_text_numbers.py` finds and repairs old ones on all three tabs (plan, then `push.py --apply`; stamps `LastUpdated` only). The first repair, 2026-10-08, fixed 51 cells (38 months, 13 percents); URLs pasted into 9 month cells were left for a person.
- **EIA values come from the NEWEST pipeline-projects release, and only a DIFFERENT value is a change (Baird 2026-10-08).** Before researching from EIA's Natural Gas Pipeline Projects workbook, run `python scripts/eia_release.py --fetch` (pulls any release EIA has posted since into `sources/eia_pipeline_projects/raw/` and re-runs `prepare.py`; `eia_crosswalk.py` does it too). Right now the newest is `EIA-NaturalGasPipelineProjectsOct2026.xlsx` (seen 2026-11-17). Change a sheet value on EIA only when the newest release states a value different from the sheet, and cite that release; an older release may sit beside it for history, never instead of it. When the newest release states the sheet's value, or no longer lists the project, change nothing and add no ref. P5905 Blackfin is why: an older release's start year (2026) would have overwritten the August 2026 value (2027). Enforced by `scripts/check_shard_coverage.py` (blocking) and `sweep_gates.py` gate P, which judge value changes only. **A project that drops off EIA's list is a finding:** EIA keeps even cancelled projects listed, so one missing from the newest release with no renamed or split entry there (`eia_release.py --dropped`; the crosswalk marks it `DROPPED`) is an existence question for its GEM row, staged as a validity concern and possibly a deletion. **A blank EIA `Miles` is NOT 0 known miles (Baird 2026-10-23):** blank means EIA gave no length, so it is no evidence about the GEM length. Never read it as zero, never stage `LengthKnown = 0` or a length change off it, and never count it as a disagreement or a confirmation; the length stays as recorded and is researched from other sources. Only an explicit `0` in EIA's cell, or the expansion-with-no-new-pipe case below, supports `LengthKnown = 0`.
- **Expansion with no new physical pipe → `LengthKnown = 0`, `Diameter = blank`.**
- **Every note a person reads is laid out to be scanned (Baird 2026-12-23):** a short first paragraph that says what is proposed, then labeled sections ("Where to find it", "Why", "What I could not find") of short "- " lines, with a blank line between sections, each source with its full URL and the page, table or row that holds the value, and no repo jargon. The one guide all GEM trackers share is `../gem-review-app/docs/notes_style.md`; pipelines additions are in `docs/reference/notes_style.md`. Applies to `researcher_notes`, `recommendation`, `monitor_reason` and verification notes.
- **`Owner<N>` is the LOWEST-LEVEL owner of the asset (Baird 2026-10-16)** — the JV, project company or operating subsidiary that holds the pipeline (NYSEG on P0310, not Iberdrola), never a parent or intermediate holding company. There is no "ultimate parent" convention. Parents are the ownership team's job (standing rule, Baird 2026-10-20): ignore every `Parent` column in research. Never research it, stage it, flag it, or mention it in notes or reports, even when it looks out of step with a new owner. A sheet parent with a validated ref naming the lower-level owner is staged as a change. Detail: `docs/reference/gem_schema.md`.
- **A new row is never appended with `Status`, `RouteType` or `RouteAccuracy` blank (Baird 2026-10-20).** `Status` needs a `Status [ref]` (no settled status: ask Baird, never stage it). Nonzero length with no route = `Not mapped (but could be — route or endpoints are known)` + `no route`; `Unavailable (cannot find route)` only after an exhaustive route search. `check_discovery_staged.py` blocks and `append_new_rows.py` aborts on a blank (Discovery SOP step 4-5).
- **Don't create duplicate entities** — `entity_lookup.py` before staging a new owner — **and
  write the owner the ownership team's way** (`entity_style.py`; `docs/reference/owner_style.md`):
  `Gazprom PJSC`, not `PAO Gazprom`; no trailing acronym (it goes to `researcher_notes` +
  `data/owner_aliases.json`); adopt the team's spelling on an exact/alias gazetteer match, a ruling
  in `data/owner_rulings.json`, or a rules result whose flags are all mechanical
  (`entity_style.adoptable()`), never on a fuzzy one. `Operator` is styled the same way (2026-10-05).
  `check_shard_coverage.py` and gate O block an un-styled `Owner<N>`/`Operator` proposal (a value
  equal to the newest snapshot is carried, not checked); `review_app/push.py` refuses a plan that
  would write one, or a name the styler holds for a person such as a stake note `(affiliate)` / `(via …)`, a multi-owner cell, or a slash between two names (Baird 2026-10-16: split into two owners or pick the accurate one; a concern's candidate too) (`--allow-unstyled` overrides; the review app shows those lines low and held); `scripts/restyle_staged_owners.py --apply`
  re-spells pending staged work in place, keeping each file's formatting.
- **A route is never auto-replaced.** A route-replacement candidate is flagged for a
  separate human branch+PR against `GOIT-GGIT-pipeline-routes`; §8 candidate geometry
  (`ROUTE_CANDIDATE` `<PID>.geojson`) stays staged in this repo until a human PR or a
  per-batch-authorized §8 step 6 apply — never fabricate coordinates, and the
  GOGET/GOGPT facility gazetteer anchors endpoints internally but is never a `[ref]`
  or a corroboration source.
- **WKT/route-format QC checks are permanently dropped** — do not rebuild them.
- **Subagent models are chosen at dispatch time, never pinned** (global standing rule —
  user-level CLAUDE.md). Repo mechanics: the saved workflows fall back to
  `MODEL = A.model || 'sonnet'`, so pass `args.model` to carry the dispatch-time choice;
  baked one-off scripts set `model:` per `agent()` call.

---

## Controlled vocabulary (locked — full table in `controlled_vocab.md`)

- **lowercase:** `Status`, `RouteAccuracy`, `PipelineType`, and — corrected 2026-08-07
  against both live tabs — `DelayType`, `ShelvedCancelledType`, `Delayed`, `Opposition`.
- **`ShelvedCancelledType` / `DelayType` are `inferred` / `confirmed`** — lowercase, and
  the dormancy-inference word is `inferred`. `Presumed` appears in neither tracker; the
  docs asserted it for months and `merge_qc` staged it. `Delayed` = `yes` (blank if not).
- **Only `FIDStatus` is capitalized:** `Pre-FID`, `FID`.
- `very high (within meters)` is a valid `RouteAccuracy`.
- **`Status = N/A` is an exclusion marker, not a status** — the row is not to be
  researched and does not belong in the database. Every research scope drops it
  (`build_ref_worklist.py`); discovery/recon keep it in the match roster so it does not
  return as a false Addition. Read tracker CSVs with `keep_default_na=False,
  na_values=[]` or pandas silently blanks it — and blanks `Researcher = NA` (Nagwa) on
  765 rows too.
- **`*CostUnits` = bare currency code** (`USD`, `EGP`, …) — never `EGP million` /
  `USD (millions)`; the magnitude goes in the cost number itself.
- When in doubt, pull a real row from the sheet and copy the exact casing.

---

## Active workstreams

1. **Reconciliation engine (GulfPub + OSM)** — the pluggable framework, generalizing
   `working_files/GOIT_SaudiArabia_Gulfpub_Comparison.xlsx` (the golden reference) to any
   source/country/commodity; also feeds the Country Sweep's recon crosswalk leg
   (`build_recon_crosswalk.py`; `build_gulfpub_crosswalk.py` is a deprecated shim). First
   standalone §2 workbooks 2026-07-28; most countries since ship recon standalone, and **a
   standalone §2 workbook is NOT picked up by a handoff packet** (read `recon_actions`; QC SOP
   → handoff contract). **OSM recon is PAUSED (Baird 2026-10-02: OSM is not reliable)** — the `deep`
   preset runs `gulfpub` only for now; the seala.ru dataset Aiganym provided is also ok to use
   (registered 2026-10-02 as `sources/seala/`, tier 4, the 31 Russia lines that diverge from GEM; scrape in `work/seala-20260917/`; never a ref, rights not established). Existing OSM runs are
   not deleted; Russia's is parked in `batches/russia-gas/parked-osm/`. Unmatched reference records
   bucket by `disposition` (Reconciliation SOP §4). Shipped engine defects, each now a rule in
   the Reconciliation SOP → "Engine invariants the bugs taught":
   - GulfPub gas `length_units` was miles read as km — fixed 2026-07-29; a manifest unit is a
     claim to verify (`notes/escalation-2026-07-29-gulfpub-gas-length-miles.md`).
   - Country scope compared with `==` dropped every multi-country transit trunk — fixed
     2026-08-12 via `normalize.country_matches()`, all GulfPub recons re-run
     (`notes/escalation-2026-08-12-multicountry-reference-filter-dropped-transit-trunks.md`).
   - Cyrillic reference names were invisible to the name axis and the health line hid it —
     fixed 2026-08-14, no bucket moved (`notes/escalation-2026-08-14-cyrillic-names-invisible-to-matcher.md`).
   - `osm_id_key` was not unique (62 features / 10 extracts; uz 6/865.8 km, kz 7/711.7 km,
     ua 26/251.7 km) — fixed 2026-08-26, no geometry lost, no re-run owed (`sources/osm/NOTES.md`).
2. **QC workbook** (`build_qc_workbook.py`) — rebuild of `GOIT_oil_ngl_QC.xlsx`
   (Status, RouteAccuracy, OtherVocab, Owner, WikiLink, Geo, NameUniqueness,
   DateLogic, Diameter, BroadSweep; route/WKT sheet dropped).
3. **Country-level research** — 80+ countries swept; Iraq, Iran, Saudi Arabia deep.

### Pending country items

One-line pointers only — the country notes hold the full open-items lists, and
staged counts regenerate via `python scripts/staged_summary.py --country <C>
--commodity <c>` (never hand-edit counts). Cross-country inventory:
`docs/research_backlog.md`. "Recons standalone" = the handoff packet does NOT carry the
§2 recon workbooks (`recon_actions=0`), so they are separate review surfaces.

- **Owner-style normalization (tracker-wide, operators/owners tab):** re-staged 2026-11-23 against the GEM entity database, not applied: `batches/owners-style/staging/update-owner-style-20261123/` (268 cells, 136 `Owner<N>` + 132 `Operator`, 236 ProjectIDs; the 10-22/10-23 stores were pushed; the official ownership export's spelling beats the database and every ruling, Baird 2026-11-24; the database spelling counts only for entities the export does not list). `scripts/stage_owner_export_sync.py` stages every Owner<N>/Owner<N>% cell that differs from the export (2026-11-24: 243 shares pushed; owner-count mismatches and name changes without refs are held). The notes below describe the 10-05 slice. The store is deliberately
  UNSCOPED (`meta.country = ""`, `meta.style_only = true`), so no country packet picks it up; the
  review app reads it as the **tracker-wide scope** (country `*`, commodity `both`;
  `staged_store.trackerwide_dirs`, `scopes.py check --country '*' --commodity both`), one name
  card per current spelling so a reviewer decides each name once. Workbook
  `batches/owners-style/deliverables/…20261005_1948_ET…` (`scripts/build_owner_style_workbook.py`);
  the 10-01 store and both 10-01 workbooks are in `batches/owners-style/archive/`. 2,878 cells
  (2,457 `Owner<N>` + 421 `Operator`; 1 cleared) on 2,334 ProjectIDs, 397 names, high 2,381 /
  medium 497; 131 held back by reason on `OO_HeldBack`. Style only, no research; the staging and
  restyle scripts read Baird's rulings from `data/owner_rulings.json`. Re-run
  `scripts/stage_owner_style.py` after a fresh snapshot — never hand-edit the JSON. Apply route =
  review-app decisions then `push.py`; a style-only line stamps `LastUpdated` only (never
  `Researcher`). **Plan + decisions:** `docs/plans/2026-10-05_owner-style-normalization.md`
  (Phase 0 and 1.1–1.2 done 2026-10-05; next: include the scope, click, push; Phase 2b parked in
  Asana gem-desk).
- **Iran (gas packet 2026-07-05 staged not applied; + oil open items):** `docs/country_notes/iran.md`.
- **Iraq (gas: full pass 2026-07-28, rebuilt 2026-07-29, staged not applied — supersedes the 07-05
  packet; §8 routes APPLIED 2026-08-03; + oil open items; 4 files to work):** `docs/country_notes/iraq.md`.
  Recons standalone; the GulfPub recon was re-run 2026-08-12 — work the newer workbook.
- **Saudi Arabia (gas packet 2026-07-08, rebuilt 2026-07-28, PARTIALLY APPLIED — check each cell
  before pasting; hinges on the P1897–P1925 class decision; oil ref-sweep partial):** `docs/country_notes/saudi-arabia.md`.
- **Egypt (gas + oil: deep sweep + recon + routes 2026-08-27, staged not applied; 7 files to work):**
  `docs/country_notes/egypt.md`. Gas researched only 40 of 127 rows — the other 87 carry unapplied
  July/August staged work (`--exclude-pids`); the deep sweeps do NOT subsume the four recon workbooks.
- **United States (gas: slice 1 batches 1-5 staged not applied, 5 files to work — batches 1-4
  rebuilt on the rule-4(e) recovery pass, batch 5 closed slice 1; all US deep-sweep workbooks re-tiered 2026-09-30 (`20260930_1455_ET`). Campaign order fixed
  2026-09-10: batch 5 -> slice 2 -> in-dev/status-review -> discovery -> maybe routes/recon.
  **Discovery's 219 new rows were APPENDED to the live sheet 2026-10-05** (P8091–P8309, gas + operators/owners
  tabs, `scripts/append_new_rows.py`, Baird-authorized; 96 monitor + 31 matched items still pending).
  **OIL WAS REOPENED 2026-12-11** — a separate US crude/NGL/refined-liquids update, guided by `docs/liquids/README.md`; gas sources and rules do not carry over to liquids):** `docs/country_notes/united-states.md`.
  Sliced, never whole-country; recon legs deliberately off (GulfPub has 10 US gas / 0 US oil
  features — nothing to diff).
- **Pakistan (gas: first-ever full pass 2026-08-07 + SNGPL crosswalk 2026-08-10, staged not applied;
  3 files to work):** `docs/country_notes/pakistan.md`. Recons standalone; 51 of 70 rows are one bulk
  map load, so `UNRESOLVED` is often the correct outcome — never delete a row off an existence flag.
- **India (gas: first-ever full pass 2026-08-10, staged not applied; 4 files to work):**
  `docs/country_notes/india.md`. Recons standalone; India is the INVERSE of Pakistan — a blank ref
  means nobody looked, so `UNRESOLVED` is unfinished, not correct.
- **Kazakhstan (gas: first-ever full pass 2026-08-11, staged not applied; 3 files to work):**
  `docs/country_notes/kazakhstan.md`. Work the handoff re-tiered 2026-09-30 (`20260930_1455_ET`; the 08-11 pair is superseded after
  cluster A's reversal); recons standalone and both re-run (GulfPub 08-12, OSM 08-14).
- **Malaysia (gas: first-ever full pass 2026-08-12, staged not applied; 5 files to work):**
  `docs/country_notes/malaysia.md`. Recons standalone; the headline is a SCOPE ruling (5 GEM rows vs
  ~150 in three sources) that gates everything else — nothing staged as Discovery until Baird rules.
- **Ukraine (gas: lean re-sweep + discovery 2026-10-02, staged not applied, in the review app;
  4 files to work; the August legs and handoffs are archived, so the 10-02 run is the only input):**
  `docs/country_notes/ukraine.md`. Recons standalone; 3.29% citation base — calibrate as the inverse
  of Kazakhstan: a blank means nobody looked.
- **Uzbekistan (gas: first-ever full pass 2026-08-26, staged not applied; 3 files to work):**
  `docs/country_notes/uzbekistan.md`. 13 of its 31 gas rows ARE Kazakhstan's (research legs scoped to
  the 18 domestic rows, recon keeps all 31); recons standalone; work the `20260930_1455_ET` handoff only (the 08-27 `0931_ET` one, re-tiered).
- **Nigeria (divestiture ownership sweep not started):** `docs/country_notes/nigeria.md`.
- **Russia (gas: campaign running — 8 regional deep-sweep batches with status review; R1 Far Eastern,
  R2 NW-operating and R3 NW in-dev delivered 2026-09-15 staged not applied; **R5 Volga delivered
  2026-09-16 as the lean-pass pilot** (`docs/sops/lean_pass.md`; ~38 k tokens/row vs R3's ~184 k, findings
  not thinned); **R4a Urals-YaNAO delivered 2026-09-21** (lean, ~45 k/row; 1 status change, P5404);
  **R4b Urals-south delivered 2026-09-22** (lean, ~55 k/row; 1 status change, P3977); **R6 Siberia
  delivered 2026-09-22** (lean, ~36 k/row; 4 status changes, 4 existence questions); **R7 Central+South
  delivered 2026-09-30** (lean, ~34 k/row; 9 status changes, 2 duplicates) — regional pass complete, all R1–R7 workbooks re-tiered 2026-09-30 (`20260930_1455_ET`); next is
  the campaign-wide fills pass over the five lean `deferred_units.json` ledgers (R4a–R7);
  GulfPub recon delivered standalone
  `20260914_1648_ET`; 33 rows carried from Ukraine/Kazakhstan/Uzbekistan/Iran/China passes excluded
  from research legs; oil out of scope this cycle; rulings + batch plan + R1/R2/R3 results in
  `notes/triage-2026-09-14-russia-gas-campaign.md`):**
  `docs/country_notes/russia.md`. Sliced by federal district from the state audit, never whole-country.
- **Israel (gas: INGL/TMNG-map batch 2026-07-23 staged not applied; Ashdod-vs-Ashkelon landfall +
  P3620 open):** `docs/country_notes/israel.md`.
- **China (gas: province-level program ahead of MZ's queue; Guangxi pilot 2026-07-30 + Jiangxi v3
  2026-09-10 staged not applied, one file each — v3 supersedes v2/v1; §8 routes applied; oil out of
  scope until post-cycle):**
  `docs/country_notes/china.md`. Scope is per-PROVINCE via `--province`, never whole-country.
- **Libya (gas: full pass 2026-07-28 staged not applied; 3 files to work):** `docs/country_notes/libya.md`.
  Recons standalone — ~100 gas rows are decided only there, and the GulfPub file's `Oil_*` tabs are
  Libya's only (untriaged) oil output.

## External tools & resources

- **Pipeline routes (GeoJSON):** `GlobalEnergyMonitor/GOIT-GGIT-pipeline-routes`
  (sibling mirror `../GOIT-GGIT-pipeline-routes`). See `docs/reference/route_conventions.md`
  + `scripts/fetch_route.sh`.
- **Scraped reference datasets:** `../GOIT-GGIT-scraping` (GulfPub PE World Map);
  registered under `sources/`.
- **GEM Project Database MCP:** wraps `gem-project-db.herokuapp.com`; auth via
  `GEM_SESSION_COOKIE` (Django sessionid; rotates ~2 weeks). Not needed for reconciliation.
- **GEM LNG tracker:** Sheet `1FjjeQD8AlQ_kQAMrohA3jAV3yZy7Lb61djt25D-4Fh8`, GID
  `243795339`; header at row index 1. Read it through `gws-gem` like everything
  else — if an anonymous CSV export still happens to work here, it is being withdrawn too.
- **SFOC sheet** (LNG carrier reconciliation): `1LwgbR4jnMrzaTIyhWeuOf0Z4Foj0lOMGEABBd58eIhY`;
  authenticated read only (Sheets `values.get` through `gws-gem`); anonymous CSV export → 401.
- **Preferred sources** + the reference-dataset registry: `docs/reference/source_roster.md`.
- **Archiving a `[ref]` document (Internet Archive).** Two different routes, and the
  distinction matters: a **Wayback capture** (`web.archive.org/web/<ts>/<url>`) is IA's
  crawler fetching the origin, scriptable anonymously; an **item**
  (`archive.org/details/<id>`) is *our* bytes uploaded under our account, which works when
  the crawler is blocked. Save Page Now only captures in **path** form
  `https://web.archive.org/save/<url>` (302 → snapshot); the `?url=`/POST form returns the
  interstitial with HTTP 200 and captures nothing — never treat that 200 as success, it
  manufactures fake backup links. **Always verify a capture** by re-fetching it through the
  `id_` raw modifier and checking the bytes are the expected type *and* the byte count
  matches live. On an SPN `520` (IA can't reach the origin though we can), fall back to an
  item upload: `internetarchive` 5.11.0 + `ia` CLI are installed, S3 keys in
  `~/.config/internetarchive/ia.ini` (mode 600, outside the repo — never commit). Item
  identifier = the **original filename stem**, per existing practice (279
  `archive.org/details` refs in the tracker), and set `source`/`originalurl` metadata since
  an item URL — unlike a Wayback URL — does not embed the origin. Verify by matching IA's
  stored md5 to the local file. Worked example + the unarchivable cases:
  `notes/escalation-2026-08-12-unarchivable-xlsx-refs.md`.
- **Python/GIS:** `requirements.txt`; QGIS, GeoPandas, shapely, fiona; EPSG:4326.

---

## When to escalate to the user

- A reference disagrees on >10% of matched rows (material conflicts), or a source
  produces >30 reference-only Additions in one country.
- A whole class of GEM values looks systematically wrong (schema misunderstanding,
  not a finding).
- Discovery surfaces >5 candidate clusters in one country.
- A QC spot-check shows >10% of sampled cells unsupported.
- An OID-unstable source was re-scraped (cross-scrape identity needs a decision).

---

## Common commands

```bash
./scripts/refresh_csvs.sh                 # pull GOIT + GGIT snapshots from the live sheet
./scripts/fetch_route.sh P5367            # fetch one route GeoJSON by ProjectID
python scripts/ingest.py --source gulfpub --commodity both --out batches/<scope>/staging/recon-gulfpub-<date>/
python scripts/reconcile.py --source gulfpub --country "Saudi Arabia" --commodity both --staging batches/<scope>/staging/recon-gulfpub-<date>/
python scripts/build_recon_workbook.py --staging batches/<scope>/staging/recon-gulfpub-<date>/ --output batches/<scope>/deliverables/pipelines_batch_<stamp>_<scope>_reconciliation.xlsx   # <stamp> from: TZ=America/New_York date "+%Y%m%d_%H%M_ET"
pip install -r requirements.txt
```

## When starting a new task

1. Confirm country + commodity scope (and, for reconciliation, the `--source`).
2. Refresh CSVs — don't work from stale snapshots for live research.
3. Load with `pd.read_csv(path, header=2, low_memory=False)`; exclude buffer rows.
4. Read the relevant `docs/workflows.md` section + SOP, then execute.
5. Run the pre-delivery checks (`docs/sops/qc.md`) before presenting.
