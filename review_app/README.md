# review_app

Review app for staged pipeline research (plan: `docs/plans/2026-09-30_review-app.md`).

**The page, the decision log, the loopback server and the single-file builder live in the sibling repo `../gem-review-app`** (shared with gogpt-researcher since 2026-10-08; `GEM_REVIEW_APP` in the environment overrides the location). Its `review_core/` holds the page (`web/index.html`, `app.js`, `style.css`), the browser-side stores (`web/static_store.js` for the single-file and artifact page, `web/gas.js` for the Apps Script page) and the generic store, server and builder; `trackers/pipelines/` holds the pipelines config (kinds, calls, concerns as rivals, the backend sync, the refresh and push routes, the page index fields) and the page extension (`web/ext.js`, `web/ext.css`). Any interface change is made there, never here. `store.py`, `server.py` and `build_static.py` here are thin shims that bind it to this repo; the refresh, the push, the dataset (`review_data.py`), the ledger, `publish.py` and the Apps Script side (`bundle.py`, `gas/`) stay here.

**After milestone 6: data builder + server/UI with line decisions (accept / hold / reject /
suggest, undo), item calls, bulk with confirm, concerns as rivals / self-resolving, session summary and
backend refresh; consumers `build_ref_workbook.py --decisions`, `apply_route_candidates.py
--decisions`, `staged_summary.py` decided counts and `update_seed.py`. `push.py` (phase 1b) does
not exist yet.**

**The claude.ai artifact is the main way to see the app** (section "Artifact version" below). The Google web app (section "Google version") is parked as of 2026-10-09: it is not republished and not tracked in `artifacts.json`, and its code stays in place. The Google decision store (the `log` tab) is still the ledger every path writes first. The loopback server stays as the build / debug tool.

```bash
python review_app/server.py                                         # the review-app batch (below), gas
python review_app/server.py --country Russia --commodity gas        # one scope; builds the dataset, opens the browser
python review_app/server.py --country Russia --country "United States" --commodity gas   # several countries, one queue
python review_app/server.py --no-build --data work/review_r7.json   # serve an existing dataset
```

**The review-app batch** (`batches/review-app/manifest.json`, managed by `review_app/scopes.py`)
says which researched countries the app shows when started without `--country`. It holds one
yes / no / later answer per country+commodity and nothing else: the staged data stays in its
staging dirs (they are the pending-state store, and every decision key names its dir). An included
country's dirs are discovered fresh on every build, so a new batch for it comes in on the next
start or `/api/refresh`. A country with nothing left to decide (every line decided by a person,
already in the backend or pushed by `push.py`, every asked item called) is left out of that build and listed beside the
country filter as "all decided, hidden"; `--include-done` keeps it, and a new batch brings it
back. The researcher asks at each delivery (`docs/workflows.md`, "Review-app batch").

**What the batch includes and excludes.** For each included country, the build reads every folder under `batches/<country>-<commodity>/staging/` that holds at least one of `staged_resolutions.json`, `staged_new.json` or `staged_updates.json`. Those three files carry the folder's scope (`meta.scope`), and the store file is what makes a folder visible to discovery and to `scopes.py`. A folder with none of the three is invisible: it holds working files, not proposals. That is why `eia-crosswalk-20260910`, `recovery-20260909`, `state-audit-20260904` and `state-audit-20260910` under `united-states-gas` never show up. They hold only CSV, JSON, Python, JavaScript and text files. A file sitting directly in `staging/` is skipped too. Inside a visible folder the code leaves out, for now, three more things. It leaves out `recon-*` folders (`SKIP_RECON_DIRS`). It leaves out route-QC records (`SKIP_ROUTEQC`). It leaves out sheet-vs-wiki diff records. A country's `staged_updates.json` is also left out, because it goes through the handoff workbook. The one update store that is read is the owner-style store, whose `meta.style_only` is set. `build_static.py` prints what it skipped, and `orphans.json` keeps the same summary under `skipped`.

One scope is not a country: **tracker-wide** (country `*`, commodity `both`) stands for the
owner-style normalization store (`batches/owners-style/staging/update-owner-style-<date>/`, an
unscoped `staged_updates.json` with `meta.style_only`; found by `staged_store.trackerwide_dirs`,
never by country discovery). Once answered yes it joins both the gas and the oil batch build under
its own "tracker-wide (owner spellings)" checkbox and is never merged into a country's view.

```bash
python review_app/scopes.py list                                     # every researched scope + its answer
python review_app/scopes.py pending                                  # researched, never answered or "later"
python review_app/scopes.py check --country Egypt --commodity gas    # exit 3 = ask
python review_app/scopes.py set --country Egypt --commodity gas yes  # or no / later
python review_app/scopes.py check --country '*' --commodity both      # the tracker-wide owner-style scope
```

Binds `127.0.0.1:8766` only (8765 is the LNG carriers app). Flags: `--country` (repeatable or a
comma list; omit for the review-app batch), `--commodity` (required with `--country`, else gas),
`--include-done`, `--dirs`, `--exclude-pids`, `--data`, `--reviewer` (default
`git config user.name`; recorded as initials, below), `--host` (loopback only), `--port`, `--no-open`, `--no-build`. The
snapshot flag is `review_data.py --snapshot`, not a server flag.
Routes: `GET /`, `/api/data`, `/api/decisions?dir=`, `/geo/<path>`, `POST /api/decide`, `/api/item`,
`/api/refresh`, `/api/push/plan`, `/api/push`, `/api/whoami` (`{reviewer, caps}`; `caps` drive which controls the
UI shows). Keyboard: `j/k` next/previous line, `J/K` next/previous pipeline, `o` open the line's
first ref, `n` show or hide the notes, `/` search, `?` help. The header's **how to** button opens a
plain-language page (`info` in gem-review-app `trackers/pipelines/web/ext.js`): what a change is, the four calls, and that an accept is
logged at once but reaches the backend sheet only through a later push. The local server's **push changes** button (needs the decision store) pulls the store, plans against the live sheet, lists every cell, and writes only after a click on "write N cells" (same `push.py` plan/apply, backup CSV and read-back), then refreshes the backend snapshot itself so pushed lines gray out as `in_backend` (a failed refresh is reported; the push stands). Clicking outside any popup closes it. Filters combine; `in_backend` lines are
hidden by default. With several `--country` values the filter bar leads with one checkbox per
country (multi-select; none ticked = all); it keys on the BATCH country of the staging dir a card
came from (`scope_countries`), not `CountriesOrAreas`, and rides in the URL as `cty=Russia|United States`.
Scope-level items get one card per country. Keys are unchanged, so decisions carry over. A line is drawn grayed once it is settled — accepted, rejected or suggested by a
person, or `in_backend` — while hold stays bright (still open); an item grays once it carries a
reviewed call (same convention as the LNG carriers app). Tier colors are the workbook's (`docs/reference/workbook_conventions.md`)
and appear on the confidence chip and the line's left border.

**Major / minor changes** (Baird 2026-10-02). Every line has a `severity`, computed by
`review_data.line_ops` / `severity` and shipped in the dataset (the page only reads it and never
re-derives it; a dataset built before the field existed parks every line on the major tab with a
`severity unknown` chip and a sticky banner saying to rebuild): a **major
change** moves a data point — fills a blank, clears a value the refs do not support, changes a
value, or is a status / route / new-row decision; a **minor change** leaves the value as it is and
only adds or re-verifies references (a once-working URL the paste text leaves out is not a change:
`push.ref_write` is additive while the value stands). Research never proposes removing a ref. A
ref that does not state the value, is gone, or cannot be opened, with no replacement URL found,
is not a line at all: it is a **concern** item (key `…|ref-check:<ref col>`, type `ref_unverified`)
for a person to open and check, and the sheet keeps the ref. A different ref for the same value is
minor; refs for a new value are major. Severity is what the line does to the cells, never its kind
(a `fill`-kind `REFS_ADDED` proposing the sheet's own value is minor), and a rival
candidate never promotes a ref-only line. **A value that differs from the sheet only in number formatting is the same value** (the snapshot shows `1,443.00` and `246,000.00` where the staged record says `1443` and `246000`; EACOP P0541, Baird 2026-11-07): the page's pair table (`sameVal`), `review_data._same`, `push.same_value` and `clean_accepts.same_value` all strip thousands separators and compare numerically, so such a row reads `same`, is never tagged `change`, and never counts as a stale basis cell. The card's tabs are **major changes · minor changes ·
items · everything** (it opens on major, or minor when the pipeline has no major change; `i`
toggles items); the queue badge reads `N major · M minor to decide`; a **severity** facet filter
(`sev=` in the URL) and an **accept all minor changes** bulk button act on it; each line carries a
`major · fill` / `minor · refs only` chip (`ops` after the dot).

**Line cards** show one now / proposed table per line: a row per paired value column (`value_cols`
with anything on either side), then the `[ref]` row. Each row carries a tag for what the line does
to that cell: `fill` (empty cell → value / refs; an empty cell is drawn empty), `change`, `clear`, `add` / `replace` / `drop` (refs),
`re-verified`, or none when it is unchanged (the value is repeated, muted). New values and added
refs are green, changed values amber (a concern's differing candidate is a third, orange "concern
candidate" row with its own accept button); each added URL gets one
verification mark (`✓`, or the failed checks). Class, default, language, batch dir, notes and
verification notes sit under "notes" (the page keeps line breaks and turns web addresses into links; how notes are written: `../gem-review-app/docs/notes_style.md`, pipelines additions in `docs/reference/notes_style.md`). Clicking the pipeline name (or the **Everything**
tab) shows every line on the pipeline, filters ignored, then its items, on one page.

- `review_data.py` turns one scope's pending staging dirs into `work/review_data.json`:
  one card per pipeline, with `lines` (ref / fill / status / oo / route / new_row: one
  decision each) and `items` (concern / routeqc / route_suggestion / monitor /
  flag / escalation / unresolved / confirmed / other: a call plus a note). Records fitting
  no kind become `other` and are counted in the summary. **Sheet-vs-wiki diff records
  (`__WIKIDIFF__`, from `scripts/wiki_alignment.py`) are left out on purpose** (Baird
  2026-10-02): the wiki will be updated automatically and is expected to drift from the sheet,
  so a disagreement is not something a reviewer decides here. They stay in the staging dirs
  and the handoff workbooks; the summary line counts them as left out.
- Reads only `staged_resolutions.json`, `staged_new.json`, `qc_flags.json`,
  `escalations.json` per dir, plus a `staged_updates.json` whose `meta.style_only` is set (the
  owner-style store); never `staged_actions.json`, `*.prior.json`, or a country-scoped update
  store (those are decided in their workbook and counted as left out in the summary).
  Read-only over `batches/` and `data/`.
- **Owner-style stores become name cards.** Every `changes` cell of the style store is one `oo`
  line (key `<dir>::<PID>|<owners-tab row>|oo:<column>:style`, no `[ref]` column: the value cell
  is written alone), and the lines are grouped by the CURRENT spelling into one card per name
  (`pid = "name:<spelling>"`, `name_card` with the styled form, cell and PID counts, basis, entity
  id and aliases) so a reviewer decides `Enbridge` to `Enbridge Inc` once and the decision fans
  out to every cell. Each line still carries its own `pid`, pipeline name, countries and fuel, and
  `push.py` plans it by PID + owners row; a `style_only` line stamps `LastUpdated` only, never
  `Researcher` (Baird 2026-10-05). A line whose live spelling has moved since staging is stale.
- `default` is `accept` iff tier is `high`, else `hold`; items have no default.
  `overlay_decisions` (via `store.overlay`) stamps each line with the sidecar decision.
- Snapshot default is the NEWEST `data/<commodity>` snapshot (`--snapshot` overrides).
  `scope.snapshot` is the one used, `scope.recorded_snapshot` the one the staging dirs name.

## Decisions

**One ledger** (Baird 2026-10-01): every decision, whichever door it comes through, is appended
to the `log` tab of the store spreadsheet (`google.json: store_sheet_id`) FIRST and to the staging
dir's sidecars second — `review_app/ledger.py`, the same 19-column row Code.gs writes. Doors:
the served Google page (Code.gs, origin `gas`), the loopback server (`store.decide(…, sink=Ledger.sink)`,
origin `local`), a Claude chat (`python review_app/ledger.py decide --key K --decision accept`, origin
`chat`), `push.py`'s `push` records, `apply_route_candidates.py`'s `apply_route_candidates` records
(origin `apply`, written after a verified §8 sheet apply), a refresh's `backend sync` records and a publish's carry-forwards.
The store is the single source of truth; the sidecars are its committed mirror (`pull.py` fills in
what the Google page wrote); the workbook, the push plan and the published dataset all read one
history. A store that cannot be written **refuses the decision** (502 on the server, exit 2 on the
CLI; nothing recorded anywhere) — there is no offline mode. `server.py --no-store` (dev/tests only)
writes the sidecars alone and says so on every start. Appending to that tab is a standing
authorization (CLAUDE.md → Hard requirements); it never touches the backend sheet, which only
`push.py` writes, asked per run. The store keeps the reviewer's address (default: the
`gws-gem-write` account's, `--reviewer-email` to override); the sidecars keep initials.
If the server stops at "cannot read the store account's address" while `gws-gem-write auth status`
says the token is valid, and every Drive/Sheets call 403s with "insufficient authentication scopes",
the cached access token predates a re-login (gws trusts the cache until it expires): move
`~/.config/gws-gem-write/token_cache.json` aside and rerun — it is re-minted from the refresh token,
no browser needed (2026-10-01).

Every staging dir gets two sidecars, committed with the batch:

- `review_log.jsonl` is the mirror: append-only, one record per decision
  `{key, dir, pid, sheet_row, ref_col, kind, decision, suggested_value, note, reviewer, ts, undecided, basis}`
  (plus `via` on a record written through the line that covers it, below; plus the ledger's
  `id, scope, batch, snapshot, origin`). `key` is `<dir>::<pid>|<sheet_row>|<colid>`; the colid is
  the `[ref]` column for a ref line, `__STATUS__` / `__ROUTE__` / `__VALIDITY__:<type>` for the
  others, and for a FILL **every value column the record proposes a value for, joined with `+`**
  (`ProposalYear+ProposalMonth`; `review_data._fill_colid`) — so the ledger row says what was
  accepted. Until 2026-10-01 a fill was keyed by its first value column alone, which logged
  P6011's ProposalMonth 6 → 9 accept as `…|ProposalYear`; `carry_forward` and `decisions.py` still
  understand that legacy form. `basis` = `review_data.basis(line)`, the hash of the backend
  cells the call was made against, which `publish.py` (drift) and `push.py` (stale) compare.
  `decision` is `accept|hold|reject|suggest` (`suggest`: see Suggest below); `note` is the reviewer's optional why: a note box appears
  beside the buttons once a line has an accept, hold, reject or taken candidate, and editing it
  re-saves that call; `ts` is ISO-8601 with timezone, stamped by the
  server along with `reviewer` (the client cannot set either). **A person is recorded by first +
  last initials, never a full name** (Baird 2026-10-01): `store.initials()` turns
  "Baird Langenbrunner" and `baird.langenbrunner@globalenergymonitor.org` into `BL` on every
  write (`decide`, `record_items`, the server's reviewer, `pull.py`); machine reviewers
  (`backend sync`, `push`) stay as they are.
- `review_decisions.json` is derived: `{generated, decisions: {key: latest record}}`, rewritten
  atomically after each append. If that write fails the log is rolled back byte for byte.

Latest record wins. **Undo** (`u`, or clicking the pressed button) appends a record with
`undecided: true`; nothing is deleted. A line is reviewed only when its latest PERSON record is
not undecided (`store.calls` / `store.speaker`): a machine record (`backend sync`, `push`) never
undecides it — `push.py` appends its `push` record AFTER the accept it wrote, and that record
becomes the line's `applied = {by, at}` (the page's "pushed HH:MM" chip; `landed` = `in_backend`
or applied by push, grayed and filtered like `in_backend`). A machine record under a key nobody
decided only pre-fills the display. A fill decided under its pre-2026-10-01 single-column key
(`…|Capacity`) still speaks for today's `…|Capacity+CapacityUnits` line until a person decides the
new key (`store.legacy_keys`). `suggest` needs a `suggested_value` or a
note and applies to lines only; item keys are refused (use `/api/item`). `/api/data` re-overlays the
sidecars on every request, so rebuilt datasets and reloads show decisions.

**One card per status call.** A status-review line and the refs-leg record that stages the SAME
Status value onto `Status [ref]` are two staged records for one decision, so the builder folds the
ref record into the status line: no card of its own, its refs and verifications join the status
card, and the line carries `covers` (one entry per folded record: key, dir, kind, classes, notes).
Deciding the status line (accept / hold / reject, undo, backend sync) writes the same
record to every covered key in the same transaction, with `via` = the status line's key, so each
staged record still has its own decision and the consumers below need no special case
(`update_seed.py` skips `via` records: one suggestion, one unit). Folded only when the partner
agrees: same row, `Status [ref]`, a Status value equal to the proposed status. A ref record that
backs the CURRENT status while the status leg proposes a change is contrary evidence and stays its
own card. A call made before a record was folded in is never back-filled: `/api/data` reports the
line's `uncovered` keys, the card stays bright and says to press the same call again.

**Concerns never hold a line (Baird 2026-10-01; the old "contested lock" that refused accept with
409 until the concern had a call is gone).** A validity concern's `contested` map is folded onto the
lines it competes with at build time (`review_data._attach_rivals`), and the line is decided on its
own, one of three ways:

- **Rival candidate.** The concern names a candidate on a column the line proposes a different value
  on: the card shows current / proposed / "concern candidate" (orange) with the concern's text and
  refs, a "rival candidate" chip, and an **accept candidate** button (`c`; with two rivals the
  button names each value). Pressing it is stored as a `suggest` whose `suggested_value` is the
  candidate (request `{key, rival: <concern key>}`; the record carries `rival`), plus a `confirmed`
  call on the concern (note "candidate accepted on <cols>") in the same write — so it reaches the
  Update seed like any confirmed concern, and `push.py` writes the candidate's cells (the concern's `contested` columns, backed by the concern's refs) like any other suggest (Baird 2026-10-02). Accept / hold / reject
  stay available and leave the concern alone. A `rival` request with any other decision,
  on a line the concern has no differing candidate for, or naming an unknown key is refused (400,
  nothing written).
- **Corroboration.** The concern's candidate equals the proposal: a "concern agrees" chip, and
  accepting the line records a `dismissed` call on the concern (note "resolved by accepted <col>
  fill", reviewer = the person) in the same write. Equality is on trimmed strings against
  `proposed_values[col]` (`store.proposed_on`; a status line's `proposed_status`); a blank candidate
  never matches. Within one request, `confirmed` wins over `dismissed` for the same concern. **A concern about the row's identity (`duplicate`, `existence`) is never closed this way (Baird 2026-12-30, P2583):** accepting a start year does not answer whether the row is the right pipeline, so it stays open until it gets its own call (`config.asks_identity`).
- **Note only.** A concern with blank candidates (the current value is disputed, nothing offered)
  or on columns no line proposes stays an Items-tab call. Under a value row it is one line of
  context ("a validity concern also questions this cell … it stays an item to call"), shown only
  while the concern has no call and no rival row or "concern agrees" chip already answers it.

**"Contested" is an item's word, never a line's (Baird 2026-10-01).** A proposed change disputes the
current value by nature, so a line on a column a concern names carries no "contested" chip and no
orange tint on its current value: it is a suggested change like any other, with a rival or agrees
chip when the concern offers a candidate. The orange `contested` chip stays on the concern item,
and the queue filter **unanswered concerns** lists the concerns nothing answers — a `contested`
map on columns no line proposes a value on (`rival_lines` empty); ticking it selects the concern
kind, and changing the kind clears it.

`/api/decide` returns the item records after the line records (item records carry `call`). Only a
person's decision writes a concern call: hold / reject / undo and machine reviewers never do, and
a concern that already has a call is left alone (a rival suggest on an already-confirmed concern
writes the line only). Undoing the line does NOT re-open the concern; undo the item call by hand
(Items tab, "no call"). The Items tab keeps every concern and names the lines its candidate sits
on ("candidate accepted on the Owner1 change by BL" / "also a candidate on the Status change"), so
the remaining queue is the concerns nothing else answers. Dict-shaped candidates some subagents
staged (`{"sheet_value", "corrected_value"}`) are normalized to the candidate string at build time
(`review_data._cand`). No Name/OtherEnglishNames linked-pair prompt: no such pairs exist in the
Russia gas data.

## Suggest

The page has no suggest button (removed 2026-12-28). When another value is right, a reviewer holds the line and writes the value and its link in the note. A hold's note is not picked up by `update_seed.py` or `push.py`, so read the held lines' notes.

`suggest` stays as a stored decision. It is what **accept candidate** writes, what `ledger.py decide --decision suggest` records for a call made in chat, and what the calls made before 2026-12-28 hold. Such a line reads "suggested: <value> by <reviewer> <time>", counts as decided (`store.reviewed`, the progress bar), is skipped by every bulk action, can be undone with `u`, and is listed under "suggested" in the Decision filter when the page has one.
Paste surfaces never carry a suggestion; `scripts/update_seed.py` routes it to an Update worklist.
`push.py` also writes a person's suggestion (2026-10-02): the suggested value goes to the cell it names —
type `Column=value; Column2=value2`, or a bare value on a line with one proposed column, a status line,
or all URLs on a ref line; any other bare value is skipped as ambiguous. Name the line's own `[ref]` column in the suggestion (`Capacity=5.8; CapacityUnits=Bcf/d; Capacity [ref]=URL`) and those URLs back the value in place of the line's proposed refs. The line's proposed refs back it.
A state / prefecture / country cell written beside an untouched location cell raises a concern (plan
output + `notes/push_concerns.csv` on apply). Rival suggests stay Update items.

## Consumers

- `python scripts/build_ref_workbook.py --staging DIR --output OUT.xlsx --decisions` (handoff packet
  or sweep workbook): the paste surfaces carry only lines a person accepted; see
  `docs/sops/qc.md` (handoff contract). It also reads the decision files of every carried source dir.
- `python scripts/update_seed.py --country C --commodity gas [--dirs ...] [--out PATH]` reads each
  staging dir's `review_decisions.json` and writes a §5 Update worklist seed
  (`batches/<scope>/staging/update-seed-<YYYYMMDD>/staged_updates_seed.json`): an update unit per
  `suggest` line (pid, sheet_row, column, ref_col, proposed_value, suggested_value, note,
  reviewer, source dir; `rival_concern` + `rival_text` when the suggest took a concern's candidate)
  and a research unit per concern called `confirmed` or `needs_research` (pid, concern_type,
  contested columns, text, note) — except one whose candidate a live suggest took, which is
  answered, not researched. Shape = `staged_updates.json` `rows` plus a
  flat `units` list; `old` / `tier` / `refs` are left empty. No decision files: empty seed, exit 0.
- `python scripts/staged_summary.py` prints `decided=12a/3h/1r/0s of 40` per dir (and
  `batches/INDEX.md` a `decided` column via `--index`); a dir with no decision file shows `—`.
  Counts are over that dir's LINE records only (resolution lines + discovery candidates), by
  the person's latest call; a line carried into a handoff packet is decided in its primary dir,
  so the packet dir shows it undecided.
- `python scripts/apply_route_candidates.py --staging DIR ... --decisions` takes its PID list
  from the accepted `route` lines instead of `--pids` (both together, or none accepted, is
  refused). Plan / review / `--apply` are unchanged.

## Duplicates tab

A pair (or group) of rows that may be one pipeline entered twice is staged as `duplicates.json` in a staging dir, in the shape the LNG carriers page uses: `groups`, each with `id`, `label`, `why`, `sources`, `confidence` (`G`, or `Y` for a judgment call) and `calls`. A call is a delete (`row_id`, `live_row`, `name`, `duplicate_of`, `why`) or a keep (`row_ids`, `apart_from`, `why`), and an id is a ProjectID. `review_app/duplicates.py` holds the full description and reads it: each group is one card on the **duplicates** tab, with the rows side by side, then accept / hold / reject on each call and a list of the values only the row to delete has. That comparison is worked out from the newest snapshot at build time, so nothing about the rows is stored in the file.

- An accepted delete is never pushed. `push.py` writes lines only, so the row is deleted by hand, on Baird's word, after any value worth keeping is moved to the kept row.
- A `duplicate` concern on one of the rows that names another of them is left out of the page, because the tab asks the same question. Other concerns stay on the row's own card.
- Corrections to the kept row are ordinary records in a `staged_resolutions.json` beside the file. Do not stage new values for a row proposed for deletion.
- First run: `batches/united-states-oil/staging/duplicates-us-liquids-20261228/` (four US crude pairs).

## Items and calls

The card's **Items** tab (`i` toggles changes/items) groups items by kind; every group starts
collapsed when a pipeline is opened (Baird 2026-10-02), and a group the reviewer opens stays
open while that card is on screen. Every item has a call selector and a note;
a change saves immediately (`POST /api/item`, same sidecars, same latest-wins and undo rules; "no
call" undoes). Call vocabulary per kind: `concern` takes `confirmed | dismissed | needs_research`
(confirmed: it stands; dismissed: closed; needs research: goes to an Update worklist); every other
kind takes `noted | todo | dismissed`. A wrong call is a 400. Item records are
`{key, dir, pid, kind, call, note, reviewer, ts, undecided}`; items in the dataset carry
`call`, `call_note`, `reviewed`, `decided_by`, `decided_at`.

## Bulk

Three header-bar buttons (right-aligned), "accept all minor changes" (refs only, the values stand), "accept all high-conf changes" (major or minor) and "accept all changes" (any confidence level), act on the open pipeline's lines that the CURRENT filters show and always
confirm with the exact count and a per-kind breakdown. They skip lines with a rival candidate (decide
those by hand) and lines a person already decided; one `POST /api/decide`. The
server is all-or-nothing: if any line is invalid the request is refused (400) and nothing is written.

**Clean accept (Baird 2026-10-02).** The header buttons only skip rival candidates, so they are
not safe for "accept everything nothing asks a person to judge". `python review_app/clean_accepts.py
--country <C> --commodity <c>` plans it (read-only: `work/clean_accepts/clean_accepts.json` records +
`clean_accepts_skipped.csv` with a reason per skipped line); then `ledger.py decide --records
work/clean_accepts/clean_accepts.json` records it as a chat batch (the ledger appends 100 records per gws call since 2026-10-14, so a bulk record no longer needs the `clean_accepts_NN.json` chunks), and `push.py` is still the only route to the sheet. A line is accepted
when it is high confidence, undecided, not in the backend (major or minor both fine) and none of
these applies: a rival candidate, a failed check on a proposed ref, class STALE / REF_UNSUPPORTED /
REF_BLOCKED, an open concern on the pipeline (pipeline-wide types, or its column; an attribution concern naming no
column blocks owner/operator lines; only `dismissed` closes one), an open QC flag other than
WikiLink_health, or an escalation naming the pipeline. Unresolved notes and `confirmed` items never
block. Anything unclear blocks. The rule is in the script's docstring; change it there.

**Auto-accept (Baird 2026-10-20).** `clean_accepts.py --column-only` is the agent's standing auto-accept: a high fill, ref or owners-tab line with a proposed ref is accepted whether it fills, changes or clears a value, unless a concern is open on a column it proposes, it has a rival or an owner-style hold, a proposed ref failed its check, or `scripts/ref_recheck.py` cannot re-open a proposed ref with HTTP 200. Status changes, new rows and routes stay with a person. Record it as the agent, `ledger.py decide --records work/clean_accepts/clean_accepts.json --reviewer CB`, then rebuild and republish the page; `push.py` (plan, ask Baird, `--apply`) is still the only way to the sheet.

## Session summary

**Not in the shared app:** this summary was switched off before the move to gem-review-app (2026-10-08) and was not carried over; the text below describes it for when it comes back.

`S` or the header "summary" button: decided / open / in-backend counts by kind, confidence and staging
dir, item calls, and what this reviewer saved in this page session, with "copy summary as
markdown".

## Refresh backend

"refresh backend" (header; confirm first, ~1 min) calls `POST /api/refresh`: runs the pull
(`scripts/refresh_csvs.sh`, read-only against the sheet, 600 s timeout), rebuilds the dataset with
the stored build args, reloads, then runs a `backend sync` pass and returns
`{snapshot, lines, synced}`. Every line now `in_backend` with no live record gets a `backend sync`
accept record ("already in backend after refresh <snapshot>"); lines a person decided or that are
already synced are skipped, so it is idempotent. Such records are machine records, never
`reviewed`. Servers started with `--no-build` answer 409 and the button is disabled
(`caps.refresh` false).

```bash
python review_app/review_data.py --country Russia --commodity gas \
    [--dirs batches/russia-gas/staging/deepsweep-r7-central-south ...] \
    [--exclude-pids P1,P2] [--snapshot data/GGIT_gas_snapshot_<stamp>.csv] \
    [--out work/review_data.json]
python -m pytest tests/ -q
```

Without `--dirs` it discovers every staging dir for the scope, handoff packets included.
The summary goes to stderr.

## Artifact version (the current way to share a batch; decisions save themselves)

The same front end as one self-contained page, published as a claude.ai artifact. It needs no
Google deployment and is the main way to see and share a batch. Same model as the GOGPT
review app's artifact (`../gogpt-researcher/review_app/README.md`); the rules below are shared.

Live page (the gas batch, published 2026-10-05 from the work profile):
https://claude.ai/artifact/31WzSbN54wUGHAaPirimcz. The first publish that day,
https://claude.ai/artifact/7h6hWAcfA52bRPHxwV8YXQ, went out from the personal profile and is
superseded: its shared log cannot be read from the work account, so do not share it.

```bash
python review_app/build_static.py                          # the review-app gas batch -> work/review_static/gas-batch.html
python review_app/build_static.py --country Ukraine --commodity gas
python review_app/import_log.py FILE.json --reviewer AL=researcher@globalenergymonitor.org --dry-run
python review_app/import_log.py FILE.json --reviewer AL=researcher@globalenergymonitor.org
```

- **One page, both commodities (Baird 2026-11-07).** The gas-batch entry in `artifacts.json` carries `"also": ["oil"]`, so the included oil countries (Uganda's EACOP work first) sit on the same page as the gas ones; each oil card keeps `commodity: oil` for the fuel filter, which splits the Oil/NGL tab into crude oil, refined products, NGL and LPG, petrochemicals, and other liquids by the row's `Fuel` (the card's `fuel`; its name when blank; `liquidGroups` in the shared app's `ext.js`), with a two-fuel row under both (`build_static.py --also oil`, `publish.merge_datasets`). Decisions still land by the staging dir in each key; `import_log.py` and `ledger.py decide` default to `--commodity both`. Push stays per commodity: `push.py --commodity oil` for the oil accepts.
- **Is the live page current? `python review_app/build_all.py --check`.** A page is a snapshot, so
  `artifacts.json` lists each live page (the artifact above) with a `published` block
  recording what it was built from, and the check says which are stale and why (interface, builder, newest snapshot,
  included countries, staged work, a new or gone staging dir, decisions). It exits 1 unless every page is fresh and
  makes no network call. To refresh the artifact: `build_all.py` (builds the stale or unmarked artifact pages; `--all`
  for every one) -> publish the printed file to its url from the work profile -> `build_all.py --mark-published
  gas-batch` (refused if the inputs changed since the build). Hooks in `.claude/settings.json` run the check at session start and on a changed
  prompt, and block a stop once when this turn changed a page's inputs without republishing.
  **One session publishes at a time.** A build takes `work/.review_publish.lock` (this session's `CLAUDE_CODE_SESSION_ID`, the pages being built, a start time) before it writes the html, and `--mark-published` releases it. While another session holds a live lock (under 15 minutes old) a build exits 3 naming that session and its start time, `--check` prints a `lock` line, the hooks say the page is being rebuilt by another session and not to publish it from this one, and the Stop hook never blocks for it. A failed build releases the lock itself; a build never marked leaves it to expire; `--force-lock` takes it over. The Stop guard compares the inputs with the start of the current turn, not the session, so another session's edit is misattributed only if it lands inside the turn and that session has not yet started its build.
  **Every `push.py --apply` and every `ledger.py decide` is followed, in the same turn and before the result is reported, by that rebuild, publish and `--mark-published`** (Baird 2026-10-16: a page that still shows pushed lines as undecided is a broken promise, not a cosmetic lag). `push.py --apply` prints the reminder as its last line.
  Logic: `../gem-review-app/review_core/pages.py`; plan: `../gem-review-app/docs/refresh.md`.
- **Build.** `build_static.py` pulls the decision store's `log` tab into the sidecars (read only on Google). If the pull fails it prints a warning and builds from the sidecars as they are, and then nothing is written to the store. It builds the dataset with `publish.build_dataset`, the same steps `publish.py` runs, and inlines it (gzip, base64) with the shared page from gem-review-app (`review_core/web`: `style.css`,
  `static_store.js`, `app.js`) and the pipelines extension (`trackers/pipelines/web`: `ext.css`, `ext.js`). Lines the snapshot already holds and no person has decided are shown as accepted by `backend sync`, in memory only: the build writes no sync record. A later `publish.py --refresh`, or the local server's refresh, records them for real. The only thing a build may write to the store is a carried decision (below). It also writes `orphans.json` next to the page: the logged decisions whose line is gone, grouped by reason (`row_renumbered`, `column_left`, `dir_skipped`, `multi_row`, `unknown`, each with a sentence saying what it means), plus the skipped-folder summary.
  The page must stay under 16 MB (the gas batch is 8 MB); narrow it with `--country` if it grows.
- **Publish from the work profile (`~/.claude-gem`), never the personal one.** With the Artifact
  tool, capabilities `{db: {}, user: {scopes: ["profile"]}, downloads: true, comments: {}}` (`comments` since 2026-10-15: it lets "push to log" wake the watching session, below). The runtime's type
  definitions describe an `email` scope that would give the page each viewer's address, but the
  publish service refuses it ("unknown scope (use \"profile\")", 2026-10-05); try it again later. The shared log and
  the download button only work for members of the publishing account's organization: the first
  GOGPT page (2026-10-02) went out from the personal profile, Amalia Llano's accepts could not save
  ("the page could not save to the artifact (invalid_argument)") and her download was refused, so
  her calls were copied into the log from a screenshot. Publishing the same file from the same
  conversation keeps the link; from another conversation pass the link as `url`.
- **Route cards and map pictures (2026-10-22).** A `route` line draws its candidate on a Leaflet map, and beside it the route already in `../GOIT-GGIT-pipeline-routes` when the two differ. A line whose geometry is already in the routes repo, or that carries an `applied` marker from `apply_route_candidates.py`, shows as already added (`review_app/route_state.py`). Under the map, "how this route was made" gives the provenance that `build_route_candidate.py` stamps on the record (`scripts/route_provenance.py`; older records get the same summary made at build time), the source map pictures and the control points. The pictures are artifact assets, never inlined: the build copies each one to `work/review_assets/<sha256>.jpg|png` and fills its url from `review_app/assets.json` (committed, keyed by picture and page url). `build_all.py --check` says `assets missing: N` when the page shows pictures not uploaded to it yet. To upload: publish the page with capabilities `{db: {}, user: {scopes: ["profile"]}, downloads: true, comments: {}, assets: {}}` first (an upload is refused until the live version declares `assets`, and declaring it makes the page organization-internal), upload the files listed in `work/review_static/<page>.assets.json` under `missing` with the Artifact tool (`asset: true`, up to 25 per call), record the returned urls with `python review_app/map_assets.py --page gas-batch --uploads FILE.json` (or `NAME=URL` pairs), commit `assets.json`, then rebuild, republish and `--mark-published`. The loopback server serves the same files at `/asset/<name>`. Basemaps: the loopback server offers live map, satellite, hybrid and gray tiles, but the artifact page cannot load outside images or map tiles, so there the routes are drawn with no background map. Each route map has an "open on a map" link that opens the route on geojson.io, on Mapbox's light, dark and satellite maps; the route travels in the link itself, gzipped (`?data=gz:`, 2026-12-19). A drawn Natural Earth background was tried the same day and dropped: it looked bad. The gray basemap pictures were dropped 2026-10-23 because they did not load well, and `review_core/basemap.py` is no longer called by `build_static.py`. The page draws a copy of each line thinned to within about 2 m (`review_data._thin`), so the geometry stays under the 3 MB page limit; the staged geojson is not changed.
- **Share by email, as an editor**, from the page's Share menu. A viewer who can only view, or
  who opens a link share, can still decide, but the banner tells them the page cannot save for
  them and their decisions stay in their browser until they use **download decisions**. There
  is no save indicator in the header; the banner speaks only when a save fails. The same banner appears when a write is refused with
  `invalid_argument`, `not_granted` or `revoked`.
- **The page is a snapshot.** Decisions already in the ledger are laid over it at build time;
  decisions made elsewhere after the build do not show until it is rebuilt and published again
  to the same link. A rebuilt page picks up the decisions a browser made on any earlier build,
  even one with a different set of staging folders (2026-10-14), and the shared log is the same collection. A page lays its owner's shared-log records over the build even when the log arrives after the 4-second load wait, and it never writes the shared log before that first read (both fixed 2026-10-14: before then, accepts made in another browser could show as fresh).
- **Pull and import before every rebuild (2026-10-14).** `build_all.py` reads only the ledger, never the artifact's shared log, so a rebuild without an import first publishes a page that leaves out every click since the last import. Those clicks are not lost (they stay in the shared log and the clicking browser), but the page shows them as fresh anywhere else. Run steps 1 and 2 of "Bring them back" first, every time. The shared log is not an archive either: when a sheet re-sort changes a line's key, the page drops the old record from its document on the next save, which is harmless only once that record is in the ledger.
- **No card without a note, and no card that offers an old value back (2026-12-25).** A `HAS_REF` / `MISSING_REF` record copies the value it checked. Once the sheet has moved on from that value the line is dropped (`review_data.echo_moved`), judged by the folder's own `worklist.json` / `worklist_full.json` first, because a snapshot pulled again the same day overwrites the research-time file. Every build then prints a `WARN` naming any undecided change that has no note: write the note, or fix why the line is there, before publishing.
- **A moved line keeps its decision (2026-10-15).** When a sheet re-sort or a restaged file gives a decided line a new key, `build_static.py` runs the same carry-forward as `publish.py`: it writes the decision under the new key to the store `log` tab first, then the sidecar. Several orphaned records that agree (same decision, call, basis and suggested value) carry the latest one. Orphans that disagree are listed and not carried. A `--no-pull` build, or one whose pull failed, only reports the carries, so its page shows those lines fresh.
- **Lines already on the sheet never count as to decide (2026-10-15).** The progress dialog, the tab counts and the left-list badge all skip them. They stay in the list, grayed, and the "hide done" switch hides them. A pipeline is done once none of its changes is left to decide, even with notes or concerns still open. An open question about whether it is a duplicate, or exists at all, keeps it listed until that question has a call (2026-12-30).
- **Where decisions go.** `static_store.js` checks each decision against the dataset's key index
  the way `gas/Code.gs` does, then keeps the record in the browser and in the artifact's shared
  database (collection `logs`, one document per viewer id, device and 250 records). Reviewers see
  each other's decisions arrive live. The page is told each reviewer's profile name, not their
  address, and records them by initials (first and last word of the name, so a one-word profile
  name gives one letter: set the claude.ai display name to first and last name). The GEM sheet is never touched: the artifact holds only the
  proposed edits and the decisions.
- **Bring them back**, from a Claude Code session on the work profile:
  1. ArtifactData, action `list`, collection `logs`, with `out_dir` set to a scratch folder: one
     `.json` file per reviewer and device lands in `<out_dir>/logs/`. The page's download is the
     fallback (the same documents in one file).
  2. `python review_app/import_log.py <out_dir>/logs/*.json --reviewer EMAIL --dry-run`, then
     without `--dry-run` (one `--reviewer` per person; the page has no addresses). It goes through the ledger like every other decision path: store `log`
     tab first (origin `artifact`, under the address given with `--reviewer`), sidecars second,
     each record keeping the id and time the page gave it. Records already imported are skipped
     by id, and a record is skipped as superseded when the log holds a later decision by a person
     on the same key. A key that is no longer in the dataset is matched the way a build carries a decision forward: when exactly one line has the same folder, ProjectID and column at another sheet row, the record goes in under that line's key and keeps the old one in `rekeyed_from`. A record that still matches nothing, or names a folder outside the dataset, is parked: it is written with its reason to `work/review_import_parked_<time>.jsonl` and left out, and the rest of the import goes ahead. Read the parked file, then rebuild and republish the page so it stops offering those lines.
  3. Rebuild the page and publish it to the same link, so the reviewer sees the decisions as
     recorded. Accepted cells reach the sheet only through `push.py` (plan, ask Baird, `--apply`).
- **push to log (2026-10-08).** The header button (labeled "push to log"; its info box links to the store spreadsheet) saves the viewer's decisions to the shared log and writes one request document, `requests/<uid>~<device>~push` (`status: "requested"`, `seq`, `records`: this browser's calls the log does not have yet, `total`: every call in this browser's log). Since 2026-10-09 a call counts only when the log does not already hold it: the build embeds the ids of page records already imported (`logged`, from `review_core.build_static.logged_ids`), a call older than a person's decision already shown on its line is left out, and the calls this browser already pushed are kept in localStorage under `review-pushed:<dirs>`. With nothing new the page sends nothing. The import still skips records already in the log by id, so a push only ever adds new calls. It never touches the ledger or the sheet itself. **Since 2026-10-15 the push also wakes the session at once:** after the request document is written, the page posts a comment and sends it to Claude (`comments.sendToClaude`, anchored on the button; editors only, inside the viewer's own click, so the page is published with the `comments` capability), and the toast says whether that went through. A Claude Code session on the work profile watching the artifact gets the comment and runs the three steps above (list `logs`, `import_log.py` dry run then real, `push.py` plan), marks the request document `status: "handled"`, shows Baird the plan, and asks "push to sheet? Y/n"; `push.py --apply` runs only on a yes for that plan. When no session is watching, or the send cannot go through, the request document alone stands: the session's cron (every 30 minutes, `requests` with `status: "requested"`) finds it. Both the watch and the cron live only in the session that set them up (a cron expires after 7 days); with none running, say "pull" in a session. Rebuilding and republishing is still a separate step.
- **Filters survive a reload (2026-10-08).** The route (filters plus the open item) is kept in this browser's localStorage per scope (`review-route:<scope>`) and restored on load when the URL carries no route, because a published artifact's frame does not keep the hash. A link with a route in it still wins. Takes effect on the next build and publish.
- The page has no refresh and no sheet push. `push.py` stays the only route to the backend sheet.

## Google version (phase 2) — PARKED 2026-10-09

Not part of the workflow right now: the artifact above is the main surface. Nothing here is deleted. Only the web app is parked. The store spreadsheet and its `log` tab below are live: every build pulls them, and `import_log.py`, `ledger.py decide`, carried decisions and `push.py --apply` write there first. If it is revived, add a `kind: google` entry back to `artifacts.json` so the freshness check covers it again, and republish with `publish.py --upload --yes` (ask Baird first).

An Apps Script web app, open to globalenergymonitor.org logins only, running as Baird
(`gas/appsscript.json`: `access: DOMAIN`, `executeAs: USER_DEPLOYING`). Same front end
(gem-review-app's `review_core/web/app.js` with its `gas.js` store adapter, plus `trackers/pipelines/web/ext.js`), same decision records, three Google objects:

| Object | What it is | Who writes it |
|---|---|---|
| Drive **data folder** | the published dataset: `scopes.json` + per scope and version `<id>.<ver>.part<k>.json.gz`, `<id>.<ver>.index.json`, optional `<id>.<ver>.geo.json.gz` | `publish.py --upload --yes` only (`gws-gem-write`; ask Baird before every run) |
| **Store spreadsheet**, tab `log` | THE decision store while reviewing: append-only, one row per decision record; column `json` is the record, the other columns are for reading and filtering in Sheets | `gas/Code.gs` only, under a script lock. Reviewers need no access to it |
| Apps Script project | `gas/Code.gs` + `gas/appsscript.json` + the generated `gas/index.html` and `gas/Config.gs` | `gas_push.py --yes` (ask Baird before every run), then a new deployment version in the browser |

Where they are (IDs in `review_app/google.json`; created 2026-09-30):

- Shared-drive folder "Pipeline reviewer app" (`1h2994w9SD1DwKCEiOXE3LN1BQdI8btYR`, in the shared
  drive that holds the backend sheet) holds the data folder `data`
  (`1A6G4O0FsiYQypsrQe214TPOqMF2ZNckp`) and the store spreadsheet "pipelines reviewer decision
  store" (`1uz0v_FoZ7zU8tlQ1yNbWua1jWrwhAu8P6BeZZm5S82g`). **Every member of that shared drive can
  open and edit both by hand.** Append-only is what the script does, not something Drive enforces:
  nobody edits, sorts or deletes rows of the `log` tab (the app counts on row order), and the tab
  is not protected (open question for Baird).
- The Apps Script project "pipelines reviewer"
  (`1QQmthEqS7HN4FiPyh7y3jjNHNfTku51XxKwdvagpVZlWIeqNWHW68fw6`) is in **Baird's My Drive**, not
  the shared folder: a Drive import ignores a shared-drive parent for a script project. It is left
  there on purpose until Baird rules: in the shared drive every member could edit code that runs
  as Baird, and Baird's role there (content manager) cannot move a file back out.

`Code.gs` opens the store spreadsheet and the data folder (their IDs come from the generated
`Config.gs`, which `bundle.py` writes from `google.json`; a Script Property `STORE_SHEET_ID` /
`DATA_FOLDER_ID` overrides it), plus the backend tracker sheet **read-only** for the live drift
check (`google.json` `backend`: sheet id, tab gids, header rows); never `UrlFetchApp`; scopes
are `spreadsheets`, `drive.readonly`, `userinfo.email`. The page shows `caps = {decide: true,
refresh: false, push: false}`: no refresh-backend and no push there.

**Live drift check (2026-10-01).** The dataset is still a snapshot (only `publish.py` rebuilds it),
but the page now asks `Code.gs liveCheck` on load, and from the "check backend" button, whether the
backend cells each line was judged against have changed since. `publish.py` writes the watch list
(`make_watch`: per tab, ProjectID, row and the value / ref / Status / RouteAccuracy cells as the line
shows them) into the scope's index file (`w`); `liveCheck` reads those tabs with `getDisplayValues`,
matches rows by ProjectID (a row inserted above only moves a row, it is not a change) and returns
the differing cells. Matching lines get a "sheet changed live" chip and join the "sheet changed since
decided" filter. It flags; it never rebuilds a proposal or touches a decision. The executing user
(Baird) must be able to read the backend sheet. A scope published before this change has no watch
list, so the check finds nothing until it is republished.

```bash
python review_app/publish.py                  # build the review-app batch + write the local mirror work/review_publish/
                                              #   (pulls the store; carries and backend syncs go to the store first, then the sidecars)
python review_app/publish.py --no-pull        # dry run: nothing read from or written to the store, carries only REPORTED
python review_app/publish.py --upload         # + list what Drive would change (writes nothing)
python review_app/publish.py --upload --yes   # do it: ASK BAIRD FIRST, every run
python review_app/pull.py [--dry-run]         # store spreadsheet -> each staging dir's review_log.jsonl (read-only on Google)
python review_app/ledger.py status            # store configured? writer address? row count
python review_app/ledger.py decide --key KEY --decision accept|hold|reject|suggest [--note N]   # a chat's decision, same door
python review_app/push.py [--include-stale]   # the ONLY route to the backend sheet; stale + already-pushed lines skipped;
python review_app/push.py --country "United States"   # plan one country's accepts only (another country's refused line no longer blocks it)
                                              #   REPLACES marks a cell whose value the reviewer saw and accepted a change to
python review_app/bundle.py [--check]         # gem-review-app web files + google.json -> gas/index.html + gas/Config.gs (generated, gitignored)
python review_app/gas_push.py                 # list how the Apps Script project differs from gas/ (writes nothing)
python review_app/gas_push.py --yes           # replace the project's files: ASK BAIRD FIRST, every run; then deploy a new version
node review_app/gas_dev/dev_server.js         # local stand-in: http://127.0.0.1:8767/?user=you@globalenergymonitor.org
```

**The record.** A decision made on the Google page is one appended row: the same record
`review_log.jsonl` holds, plus `id`, `scope`, `batch` (one id per request, so a bulk action is one
batch), `snapshot` and `basis` (below) and `origin: "gas"`. `reviewer` is the Google login and `ts`
the server clock; the client can set neither. Latest row per key wins; undo appends. `pull.py`
copies rows it has not seen (by `id`) into the staging dir each record names and regenerates
`review_decisions.json`. **The pulled logs hold initials, not the address** (Baird 2026-10-01, replacing the
2026-09-30 `b*@domain` alias): `baird.langenbrunner@globalenergymonitor.org` is written as `BL`
(`store.initials`: the local part split on `. _ - +`, first letter of the first and last parts;
a one-part address gives one letter), because the staging dirs are committed. The store
spreadsheet keeps the full address (Code.gs needs it for identity and the clash check) and is the
authority on who decided what; two reviewers with the same initials share them in git, and the
pull prints `SHARED INITIALS` when the store holds such a pair. `publish.py` puts the full address back into the dataset it
sends to the private Drive folder, so the page and its "decided by" filter show one name per
person. So the consumers (`--decisions`, `update_seed.py`, `staged_summary.py`)
are unchanged and git holds the second copy of the history. **Pull before building a workbook from
decisions.** The loopback server, a chat (`ledger.py decide`) and the Google page all append to the
same `log` tab (→ Decisions, "One ledger"), so a decision made anywhere is in the store the moment
it is made; a pull only brings home what the Google page wrote.

**Two reviewers at once.** Every write runs under the script lock and carries the last store row
the page has seen. If someone else's record for the same key landed after that row, the write is
refused, nothing is saved, the page shows their call and a banner naming them; pressing again
overrules it (both rows stay in the log). A bulk request is all-or-nothing. Open pages poll every
45 s and show other reviewers' calls with a toast; "more filters > decided by" filters on reviewer.

**The backend moving under a decision.** `publish.py` stamps each line with `basis`, a short hash
of the backend cells the proposal was judged against (current value, current refs, current status,
current route accuracy), and the script copies `basis` + `snapshot` into every record. At the next
publish, a line whose latest person record has a different basis gets `drift` (chip on the card,
"sheet changed since decided" filter, count in the publish report). **A drifted decision STANDS**
(Baird 2026-09-30): it stays decided, counts as decided, and reaches the workbook like any other;
the flag is the prompt to look again, and looking again is the reviewer's choice. Nothing is
reopened or reverted by the app.

**A renumbered row.** The decision key holds the sheet row, so a row inserted above a pipeline
would leave its decisions matching nothing. At every publish, `publish.carry_forward` re-keys a
person's orphaned decision when exactly one line or item of the new build has the same staging
dir, ProjectID and column (or, for a fill decided under the pre-2026-10-01 single-column key,
exactly one multi-column fill key naming that column), nothing is recorded under that key yet,
and no other orphan wants it:
a copy of the record is appended to the log under the new key (`rekeyed_from` = the old key;
reviewer, time, basis and snapshot kept; the old record is never rewritten) and the report counts
it as "carried forward". Whatever does not meet that bar is reported as an **orphan** and left
alone, to be re-decided by hand. Known limits: a ProjectID with several rows (segments) is
ambiguous by nature, and a decision made on a page still showing the previous version, under the
old key, is carried at the NEXT publish, not before.

**Publish, versions, limits.** Each publish writes a new version of the scope's files, then
rewrites `scopes.json` (the switch), then trashes that scope's versions older than the previous
one. The script caches `scopes.json` for 60 s, so the app serves a publish within a minute, an
open page reloads itself in place on its next poll, and two publishes of one scope inside a minute
are to be avoided. A publish runs `pull.py` first and stores the cursor (last store row read) in
the scope: the published dataset already holds every decision up to it and the app lays only later
rows over it. Every write reads the store rows after that cursor, so republish every few thousand
decisions to keep writes fast.

**Deploying.** Done 2026-09-30: the data folder, the store spreadsheet (its `log` tab set up as
the script would: plain-text cells, Calibri 10, bold frozen header), the Apps Script project
(created by a Drive import of `bundle.py --project`'s JSON, no clasp and no paste), `google.json`
filled but for `web_app_url`, and the first `publish.py --upload --yes` (review-app gas batch).
**Deployed 2026-10-01** by Baird in the browser (Deploy > New deployment > Web app, Execute as
"Me", access "Anyone within Global Energy Monitor"; the three permissions approved); the web app
URL is `google.json: web_app_url`. It is domain-restricted: an anonymous GET 302s to the GEM login.
Reviewers need only a globalenergymonitor.org login and that URL — no repo, no `gws`, no access to
the store spreadsheet. A code change needs `gas_push.py --yes` AND Deploy > Manage deployments >
edit > Version: New version, or the page keeps serving the old build. **Milestone 0 next:** open `<web app
url>?spike=1` as Baird and have a colleague open it too: it prints what `Session.getActiveUser()`
returns for each (the script refuses every call with 403 when that is empty) and times a 1 MB
round trip. Later code changes: `gas_push.py --yes` replaces the project's source (untested
against a real project beyond the plan; the first real push should be watched), and the web app
keeps serving its deployed version until Baird picks Deploy > Manage deployments > edit >
Version: New version. clasp (Google's command-line uploader for Apps Script) is not needed.

**Testing without Google.** `gas_dev/` runs the real `Code.gs` under fakes (`stubs.js`: the
spreadsheet, the Drive folder, the cache, the lock, the session) and serves the real bundle;
`?user=<email>` stands in for the login, `GET /store` shows the fake log, and nothing there
reaches Google or the staging dirs. `tests/test_review_gas.py` holds the script to the Python
store (same requests, same records), `tests/test_review_gas_e2e.py` drives two reviewers in a
headless browser, `tests/test_review_publish.py` / `test_review_pull.py` / `test_review_bundle.py` /
`test_review_gas_push.py` cover the rest. The script and browser tests skip without node / playwright.

## Suggested improvements (later)

- The `independent` flag (second independent publisher) was dropped from the line card
  (2026-09-30); if it is wanted again, a filter or a per-pipeline tally fits better than a chip on
  every line.
- The same Status proposal staged in two batch dirs shows as two identical-looking cards now that
  the batch name is off the header; fold them like `covers`, or mark the duplicate.

