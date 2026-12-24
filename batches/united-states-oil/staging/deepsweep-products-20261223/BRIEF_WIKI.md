These shards are already complete from the main sweep. This pass only reads the wiki's outside citations and adds what they support.
- Do NOT delete, replace or duplicate anything already in the shard. Keep the existing status review and validity records exactly as they are; do not write new ones. If a citation contradicts one of them, save a `--lead` that says so in plain words.
- If a citation states a value that the shard already has a `fills` record for, add its URL to that record's `proposed_refs` and its check to `verifications` by re-saving the same record in full (same `ref_col`, `sheet_row`, `values`, existing refs first). Do not weaken a value the main sweep sourced from a newer document: a citation from an older year that states an older figure is `no_value` with a short note.
- Only add a new record when the shard has none for that cell and the page states the value.
- Many citations are company home pages, maps or news about an outage. `no_value` with a one-line reason is the right answer for those.
- Wikipedia, McKinsey Energy Insights and FracTracker pages are secondary: read them, but add them as a ref only if nothing better is on the record.
- For citations marked dead or blocked, try `python scripts/fetch.py <url> --head 20000` once. The Internet Archive is unreachable from this computer right now, so do not loop on it. Record `blocked` or `dead` with what you tried; a separate retry is running.
- Several rows share the same citations. Read each page once, then write one `--wiki-read` record on every row that lists it.
- Notes are read by people: short plain sentences, no jargon, American English, the full web address, and where on the page the value is.
- You may not open gem.wiki itself; the citations are already harvested. Never edit any wiki page.
