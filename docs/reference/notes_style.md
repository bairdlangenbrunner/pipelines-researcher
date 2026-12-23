# How to write notes people can read (pipelines additions)

**The rules are in the shared guide, `../gem-review-app/docs/notes_style.md`** (the sibling checkout, `$GEM_REVIEW_APP` if set). Read it first: the layout with a short first paragraph and labeled sections, naming sources with their full URLs, saying where to find each value, plain words, and the before and after examples. Change a general rule there, not here (Baird 2026-12-23). This page holds only what is special to the pipeline trackers.

It applies to every `researcher_notes`, `recommendation`, `monitor_reason` and `verifications[].note` in staged JSON (the review app shows them at the bottom of the card), and to country notes, memos and workbook text.

## Special to pipelines

- **No script output in a note (Baird 2026-12-23, P2609 Saddlehorn).** `[QC] independent=yes claimed on 0 surviving ref(s)…`, `[ORCHESTRATOR AUDIT …]`, `[reclass …]` and `name_found=true` mean nothing to a reader. The merge scripts put such messages in the record's `qc_log` (`scripts/clean_notes.py`), and `scripts/check_shard_coverage.py` blocks a new shard that has any in its notes.
- **Never in a note:** ref, tier, staged, shard, leg, unit, worklist, gate, lane, orphan, fill, recon, harvest, class codes (`REFS_ADDED`, `UNRESOLVED`), rule numbers ("rule 7"), `independent=false`, or `Column=value`. Say "the sheet", "the source", "the length".
- **Name another pipeline by its name and ProjectID**: "the Portland Xpress line, P2588".
- **Spell out on first use:** FERC (Federal Energy Regulatory Commission), EIA (Energy Information Administration), FID (final investment decision), FEED (front-end engineering design), EPC (engineering, procurement and construction), bcm (billion cubic meters), MMcf/d (million cubic feet per day).
- **Where to find it, for the usual sources.** An EIA workbook: the release month, the sheet name, the project name in the row, and the column. A FERC document: the docket number, the document's date and title, and the PDF page. A foreign-language page: quote the original words, then give the English.
- **Unit conversions stay in the note**, never in the value: "The source says 1,750 miles, about 2,816 km."

## Typical labels

| Record | First paragraph | Sections that usually help |
|---|---|---|
| a source for a value already on the sheet | the value stays, and how many sources are added | Where to find it; Watch out |
| a new or changed value | the column, the old value and the new one | Where to find it; Why; Why the sources differ |
| a status change or a dormancy inference | the old and new status and the year | What the sources say; How the year was worked out; What I could not find |
| a concern about the row | what is in doubt and what I suggest | What the sheet says; What the sources say; What I suggest |
| nothing found | which value has no source | Where I looked; What I could not find |
| a new pipeline | what it is, who is building it, and where it runs | Status; Length and capacity; Owner; Route; What I could not find |

## Phrases the scripts look for

These have to be in the note even though they read like shorthand. Put them on their own lines at the end.

- A page that was blocked or could not be opened: `scripts/check_shard_coverage.py` needs the note to name the fetch script, for example "How I opened the page: with fetch.py, on its second method." or "I tried all three methods in fetch.py and none opened the page."
- A candidate that matches a pipeline GEM already has: `OtherEnglishNames suggestion: <name>`.

Two kinds of note are copied into a cell of the live sheet, so keep them shorter: a route candidate's note goes into `RouteNotes` and is one plain paragraph with no sections, and a new pipeline's note goes into `ResearcherNotes`.

## Older notes

Notes written before 2026-12-23 keep their old layout. Rewrite one when its record is worked on again. Never rewrite notes in bulk, and never add a page number or a quotation that was not recorded at the time without opening the source.
