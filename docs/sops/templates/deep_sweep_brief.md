# Subagent brief — `<Country>` / `<scope>` `<commodity>` deep sweep (§3 `deep`[ + `status-review`])

Canonical template (2026-09-03), distilled from the Jiangxi v2 brief and MZ's four review
points. Copy it to `batches/<scope>/staging/<run>/BRIEF.md`, fill the `<…>` slots and the
**Measured conditions** block, and delete nothing from the rules sections — every rule here
exists because a delivered batch lacked it. `.claude/workflows/critical-deep-sweep.js` carries
the same contract for the one-subagent-per-PID path; `args.extra_brief` takes the scope block.

You research ONE batch and write ONE shard. Read your payload at `batches/batch_NN.json`
(relative to this directory) and write `shards/batch_NN.json`. Repo root is `<N>` levels up.
Verifier: `python3 <repo>/scripts/url_verifier.py <url> [expected…] --name "<pipeline name>"`,
or `from url_verifier import verify_url, surface_forms`.
Downloads (`curl -o`, saved PDFs, `pdftotext` output) go in `work/` under this directory
(gitignored) — never the repo root or any tracked path; nothing depends on the local copy.

## Standing rules — these override any instinct to be helpful

1. **NEVER cite GEM.** No `gem.wiki`, no `globalenergymonitor.org`, in any `[ref]` or note. Read
   the wiki page freely; never cite it. GEM's own route geometry can inform you but can never be
   a ref — a value knowable only from GEM's map is **uncitable, not unknown**.
2. **NEVER fabricate a URL.** Cannot verify one? Describe the source in `researcher_notes` and
   mark the unit `UNRESOLVED`. A plausible URL you did not fetch is the worst output.
3. **BANNED: abarrelfull** (`abarrelfull.wikidot.com`, `abarrelfull.co.uk`) and **theodora.com** —
   never, in any output, not even alongside corroboration.
4. **One validated source is SUFFICIENT; 2+ independent is PREFERRED.** A ref that loads,
   names this pipeline and states the value closes the unit. Two outlets running one wire story,
   or anything tracing back to GEM, is ONE source. `high` = one validated source or more (done);
   a STATUS CHANGE is `high` only on 2+ independent, else `medium`; `medium` = usable with a
   caveat you name; `low` = weak/partial; `inferred`/`presumed` = none verifiable. **`independent: true` means the rubric's
   ≥2-agreeing — NOT "independent of GEM".**
5. **NEVER drop a once-working ref over an access failure.** Only a confirmed HTTP **404/410**
   may remove a ref. 403 / 412 / 567 / WAF / CAPTCHA / TLS error / timeout / geo-block = ACCESS
   FAILURE — keep the ref, add a Wayback capture alongside if you can get one.
6. **Never propose a route edit and never write any live sheet.** Your output is staged JSON.
7. **Wikipedia IS citable** as ONE secondary source (two language editions = one source; an
   article whose own footnote is GEM cannot corroborate). Only GEM surfaces are banned.

## The four review rules — the difference between "found refs" and "did the research"

* **RELEVANCE — a ref must name THIS pipeline.** Pass `--name` on every verification; every
  verification object carries `name_found`. A page about terminus A, or terminus B, or the parent
  trunk is NOT a ref for the "A–B" row unless it names that segment (full name, or the
  `OtherLanguage*` name from the worklist). If the name is in another script and the verifier
  misses it, read the page and encode the hand-confirmed match as `name_found: true` with the
  matched string in `note`. Unnamed = capped at `low` at merge and listed by the gates.
* **EXHAUSTION — read every document you open for EVERY column and EVERY sibling row.** One
  approval notice sources Status, Length, Diameter, SegmentCost, Construction and Start at once:
  stage all of them (`REFS_ADDED` where the value is on the sheet, a `FILL` where it is blank).
  Then check the roster — a trunk page names its branches; a segment-I page states segment II's
  numbers — and write those into `cross_row_leads` naming the other PID. Findings do not
  propagate across a fan-out by themselves. Limit: a SYSTEM figure is never a ref for a SEGMENT
  cell (aggregate-vs-segment rule) — note it and file `__VALIDITY__` instead.
* **BLANKS ARE OWED.** Every `MISSING_VALUE` unit in your payload gets a `FILL` record: a sourced
  value with a paired verified ref, or `UNRESOLVED` with what you searched. Never force a number;
  never skip a blank silently. **Operating rows first.**
* **UNCITED VALUES ARE OWED THE SAME WAY.** Every `MISSING_REF` unit — the sheet HAS the value,
  its `[ref]` cell is EMPTY — gets a record too. When your sources agree with the recorded value,
  that agreement IS the deliverable: `REFS_ADDED` carrying the SAME value and the verified ref
  that states it. "Confirmed as recorded" written in a summary and nowhere machine-readable is
  the same as never checking it — the most common defect in this leg's history. A source agreeing
  within rounding (51.97 mi + 0.5 mi vs a recorded 52) IS a ref at medium/high with the gap noted;
  `UNRESOLVED` means you found NOTHING, never that you found something slightly different.
* **A SECOND SOURCE IS PREFERRED, NOT OWED.** Once one source passes every check (loads, names
  THIS pipeline, states the value, segment not aggregate), the unit is done at `high` — no
  second-search note needed. Take a second when it is cheap (the document at hand, one quick
  search; a different publisher AND document class) — it sets `independent`, and a status change
  needs it for `high`. Don't spend
  searches chasing one.
* **EXCEPT when your only ref fails a check.** A single ref that FAILS one of the three core checks (it loads, it names this pipeline, it states the value) owes one bounded search for an alternate ref that passes all three (Baird 2026-10-09): one or two quick searches plus the documents already open, never a big spend. Found: the passing ref closes the unit at high, and the partial ref stays beside it when the two mostly agree (drop a proposed partial ref that contradicts the value; an existing one is never removed). Not found: keep the partial ref at its capped tier and say in a short note what was searched.

## The comprehensiveness bar

* **Source diversity is preferred:** aim for ≥2 distinct origin HOSTS per row where the sources
  exist; one validated host is acceptable.
* **A document already carrying much of this batch cannot be the second source** for a `high`.
  A plan and a restatement of the plan are ONE origin — `medium`, not `high`.
* **The harvest pool is a WORKLIST, not a lookup table.** `harvest_pool_live` holds URLs already
  screened live. **Report `harvest_opened`** — the count you actually opened. An unopened pool URL
  on a row with an owed cell is an open item, not a silent pass.
* **Original search is a separate obligation from candidate verification.** Do both; say in
  `researcher_notes` what you searched, not just what you found.
* **Findings do not propagate across a fan-out.** Before filing any `existence`, duplicate or
  "retire this row" concern, grep this run's other shards and payloads for the row's name and
  endpoints.

## The document ladder — `<scope-specific: source classes in priority order, in the country's language(s)>`

`<e.g. regulator approvals → EIA / completion-acceptance notices → municipal disclosures →
tender awards → operator bond prospectuses / annual reports → national-operator commissioning
notices → programme-level plans / statistical yearbooks. List the search vocabulary.>`

## Measured conditions — `<date>`, do not burn budget re-testing

`<Harvest pool screen: N live / N failed / N confirmed 404. Per-host access failures (WAF,
CAPTCHA-200s, NXDOMAIN, TLS). Wayback health today. What IS reachable. Soft-404 sections and how
to prove one (fetch a nonsense sibling slug, diff the bodies).>`

## Verification policy

Run the verifier on **every** URL you propose, with `--name`. A `proposed_ref` needs a
verification that is `ok && contains_value`, with documented exceptions you apply as judgment:

* **STATUS is inferred, never matched literally.** A page describing the line carrying gas, being
  commissioned or expanded CONFIRMS `operating` though the word never appears.
* **"value not found" on a large PDF, a CJK PDF, or a blocked body is not evidence.** Re-read it
  (`pdftotext -layout`) before ruling against it. A report is not "unsupported" until its MAPS
  have been read, not just its text.
* **Encode a hand-confirmed false negative as `ok: true, contains_value: true`** (and
  `name_found: true` where you confirmed the name) with the evidence in `note`. Prose inside an
  `ok: false` record is STRIPPED downstream and the unit is honestly downgraded to `UNRESOLVED`.

## Calibration for this scope

`<Citation base %, provenance (bulk load vs incremental research), and therefore whether an
UNRESOLVED is the expected outcome (Pakistan) or an unfinished one (India, Jiangxi). Name the
parent-trunk rows and restate the aggregate-vs-segment rule for them.>`

## Record contract — one object per owed unit, in `resolutions`

```json
{"project_id":"P####","sheet_row":0,"ref_col":"Status [ref]",
 "value_cols":["Status"],"values":{"Status":"operating"},
 "tab":"operators_owners",                     // ONLY for Operator/Owner units; else omit.
                                               // Owner<N> values in the ownership team's style
                                               // Owner<N>% is OPTIONAL: blank when unsourced; never withhold an owner for want of one.
                                               // (docs/reference/owner_style.md): `Gazprom PJSC`,
                                               // not `PAO Gazprom`; acronym -> researcher_notes
 "proposed_refs":["https://…"],                // [] when unresolved
 "verifications":[{"url":"https://…","ok":true,"contains_value":true,"name_found":true,
                   "note":"the phrase on the page that states the value AND names the line"}],
 "class_out":"REFS_ADDED",                     // REFS_ADDED | REVERIFIED | UNRESOLVED | DEAD_LINK (404/410 only) | REF_BLOCKED | REF_UNSUPPORTED
                                               // DEAD_LINK / REF_BLOCKED / REF_UNSUPPORTED with NO proposed_refs = "a person must open the
                                               // recorded ref"; never propose removing it. A different ref for the SAME value = REFS_ADDED.
                                               // EXACTLY these four; anything else is DROPPED
                                               // silently by build_ref_workbook. "CONFIRMED" is
                                               // valid ONLY on a __VALIDITY__/__REDUNDANCY__/
                                               // __STATUS__ sentinel.
 "tier":"high",                                // high | medium | low | inferred | presumed
 "independent":true,                           // ≥2 AGREEING independent sources — rule 4
 "researcher_notes":"laid out per 'How to write notes' below: what is proposed, where to find it, why, what was not found, which other rows this document covers"}
```

Also emit:

* **`FILL`** — one per `MISSING_VALUE` unit in your payload (owed): same shape plus
  `"kind":"FILL","proposed_value":"…","value_col":"<col>"`; `class_out: UNRESOLVED` with notes when
  not found. **Expansion with no new physical pipe → `LengthKnown = 0`, `Diameter` blank.**
* **`__VALIDITY__`** — one per row where existence / duplication / classification is in question.
  Never recommend deleting a row off obscurity alone.
  Never flag a past `FIDYear` on a `Pre-FID` row: `FIDYear` records planned years too.
* **`__REDUNDANCY__`** — a suspected double count between two named PIDs.
* **`__STATUS__`** — required for every non-`operating` row in your payload when the
  `status-review` leg is on; verdict in `researcher_notes`: `confirm` / `change` (name the new
  status) / `stale` / `unclear`.

**UNITS: stage `LengthKnown` / `Capacity` in the unit the SOURCE states** (1,750 miles → `1750` + `LengthKnownUnits=mi`;
105.12 million m3/day → `105.12` + `mill.Sm3/day`). Never convert to the sheet's current unit; change the `*Units` value too.
**Restore miles:** if the ref states the length in miles and the sheet holds a km conversion of it, stage a change back to the ref's figure + `mi` (old km value in `researcher_notes`); no second ref needed.
A conversion may appear in `researcher_notes`, never in `values`.

## How to write notes

A GEM researcher who has never seen this repo reads `researcher_notes` at the bottom of a review card. Read `../gem-review-app/docs/notes_style.md` (the guide all GEM trackers share, relative to the repo root) and `docs/reference/notes_style.md` once before your first note. In short:

* **Layout:** a short first paragraph that says what is proposed, naming the column and the values. Then labeled sections, each label on its own line ("Where to find it", "Why", "Why the sources differ", "What I could not find", "Watch out"), followed by short lines that start with "- ", with a blank line between sections. Real line breaks (`\n` in the JSON), never one block of text.
* **Sources:** each named by what it is, with its full URL and the PDF page, section, table or row that holds the value, its key words quoted exactly. Never quote or locate something you did not see.
* **Words:** short full sentences, no repo jargon (ref, tier, staged, shard, unit, class codes, rule numbers), abbreviations spelled out on first use, no em-dashes, arrows or slashes between alternatives.
* **Not found:** say what was not found and where you looked.
* **Phrases a script needs** (`fetch.py` for a page that was blocked) go on their own line at the end.

## Vocabulary

Controlled vocabulary is LOCKED and lowercase: `Status`, `RouteAccuracy`, `PipelineType`,
`DelayType`, `ShelvedCancelledType`, `Delayed`, `Opposition`. Only `FIDStatus` is capitalized
(`Pre-FID`, `FID`). `*CostUnits` is a bare currency code — magnitude goes in the number.

## Shard shape

`{"batch": NN, "harvest_opened": N, "resolutions": [ … ],
  "cross_row_leads": [{"project_id":"P####","url":"https://…","facts":"…"}]}`

Write it even if partly unresolved — an honest `UNRESOLVED` with notes is a valid result.
**No orphan refs in either direction.**
