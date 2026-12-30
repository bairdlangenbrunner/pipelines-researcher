#!/usr/bin/env python3
"""Keep the wiki overhaul tab of the backend sheet (gid 1473484672) listing every gem.wiki page the agent has saved.

The tab is found by its gid, never its name: it was renamed 2026-12-28 to `Wiki overhaul (starting Nov 2026)`.

One row per page: pipelinename (the page title), wiki (its URL), last updated (full timestamp, Eastern, `2026-11-10 17:41 ET`), reason
(plain words for what the edits did, newest first), new design (`yes` when the saved page has the current layout,
else `no` with the gaps in out of date). Baird asked for it 2026-11-09 and gave standing permission
to update this one tab on every wiki save; it covers that tab only, upsert only, nothing else in the sheet.

wiki_save.save() calls record() after every save, so nothing needs to be done by hand. A failed sheet write
never fails the wiki save: the entry goes to work/wiki_log_pending.jsonl and the next record() (or --flush)
writes it.

    python scripts/wiki_log.py --rebuild --since 2026-07-01            # plan the tab from the account's edit history
    python scripts/wiki_log.py --rebuild --since 2026-07-01 --apply    # write it
    python scripts/wiki_log.py --design --apply                         # re-check every listed page against the current design
    python scripts/wiki_log.py --gaps --since 2026-11-09 [--apply]     # find saves that skipped the log (another tool, a browser paste) and add them
    python scripts/wiki_log.py --flush                                 # write entries a failed save left behind

The rebuild counts an edit as the agent's when it is in the main namespace, on or after --since, and its edit
summary is not empty and not only MediaWiki's automatic "/* Section */" label (those are hand edits in the
browser), and the page is a pipeline page (terminal, FSRU and power plant pages saved by the terminal repos
under the same account are left out). The account is Baird's own, so edits before July 2026 are his.
"""
import argparse, json, os, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

SHEET_ID = '1foPLE6K-uqFlaYgLPAUxzeXfDO5wOOqE7tibNHeqTek'
TAB_GID = 1473484672   # the tab is looked up by gid, so renaming it breaks nothing (Baird 2026-12-28)
HEADER = ['pipelinename', 'wiki', 'last updated', 'reason', 'new design', 'out of date']
PENDING = Path(__file__).resolve().parents[1] / 'work' / 'wiki_log_pending.jsonl'
ET = ZoneInfo('America/New_York')

_REASONS = [
    (r'moved page', 'page renamed'),
    (r'^Redirected page|Changed redirect target', 'redirect'),
    (r'^new (gas pipeline )?page|^new page|^Created (blank )?page|^network page', 'new page'),
    (r'restore orphaned ref', 'restored missing citations'),
    (r'full-width map|sentence-case|map colors', 'layout update'),
    (r'self-evident|table pointer|segment-count', 'removed the segment table sentence'),
    (r'links to missing pages|empty subsections', 'removed links to missing pages'),
    (r'^add background', 'added Background text'),
    (r'white edge', 'map lines given a white edge'),
    (r'tense|status|grammar', 'status, tense and grammar fixes'),
    (r'dead|archive|links? moved|moved .*links|shortlink|giignl|banned|a barrel full|wayback|sohu|unbracket|citation|\bref', 'fixed citation links'),
    (r'^generated from the tracker|^regenerate|^rebuild|generated from the tracker', 'page rebuilt from the tracker'),
    (r'new segments|add segments', 'added segments and redrew the map'),
    (r'map|route', 'route map update'),
    (r'table|heading|column|font|location wording|number the segments|lead|Ownership|stylesheet|see-all', 'layout update'),
]


def reason(summary):
    for pat, words in _REASONS:
        if re.search(pat, summary or '', re.I):
            return words
    return (summary or 'edit').strip()[:80]


# Pages the terminal researcher repos edit under the same account; they are not pipeline pages.
NOT_PIPELINE = re.compile(r'Terminal|FSRU|FLNG|Power Plant|Offshore Port|Deepwater Port|Offshore Oil Port|'
                          r'^LNG |LNG$| LNG (Hub|Cluster|Project|\()', re.I)


def is_pipeline_page(title):
    return ':' not in title.split(' ')[0] and not (NOT_PIPELINE.search(title) and 'Pipeline' not in title)


def design_gaps(text):
    """What a page's saved wikitext lacks of the current page design (generate_pages.py as of 2026-11-09).
    [] = new design; None = a redirect. When the generator's layout changes, add the new rule here."""
    v = text or ''
    if v.lstrip().upper().startswith('#REDIRECT'):
        return None
    if 'COMMENT 1:' not in v or 'gem-statusdot' not in v or '#d4d8de' not in v:
        return ['old page layout (bullet lists or the pre-November tables)']
    f = []
    if '#display_map' in v and ('Pipeline map/styles.css' not in v or 'width=100%' not in v):
        f.append('old map')
    for col in ('Operator', 'Owner', 'Parent'):
        if not re.search(r'^!(?:[^|\n]*\|)?\s*' + col + r'\s*$', v, re.M):
            f.append(f'no {col} column')
    if re.search(r'^!(?:[^|\n]*\|)?\s*Inactive year', v, re.M | re.I):
        f.append('inactive year column')
    if '[[Category:' in v:
        f.append('categories')
    if re.search(r'^==\s*Ownership\s*==', v, re.M | re.I):
        f.append('separate Ownership section')
    if 'The table below lists' in v:
        f.append('table pointer sentence')
    if re.search(r'Its \d+ segments|segments are in ', v):
        f.append('segment count sentence')
    if 'Segment table/styles.css' not in v and 'The map below shows' in v:
        m = re.search(r'Table 1:.*?\n\{\|(.*?)\n\|\}', v, re.S)
        if m and m.group(1).count('\n|-') <= 1:
            f.append('map sentence on a one-segment page')
    lead = re.sub(r'<ref.*?(</ref>|/>)', '', v.split('==Location==')[0], flags=re.S)
    if re.search(r'(considered|presumed|inferred)[^.]{0,20}(cancelled|shelved)|no (news|updates)', lead, re.I):
        f.append('dormancy sentence in the lead')
    loc = re.search(r'^==Location==\n+(.*?)\n', v, re.M)
    if loc and not re.match(r'\s*(=|\{\||<templatestyles|\{\{#display_map|<div|\[\[File|\d+ of \d+ segments have a mapped route)', loc.group(1)):
        f.append('sentence in Location')   # route table and map only, no sentence (Baird 2026-11-09)
    if 'SYSTEM/NETWORK INFO' in v:   # the raw backend marker, never shown; "Full system/network info" is fine (Baird 2026-11-09)
        f.append('SYSTEM/NETWORK INFO shown as a segment name')
    return f


def stamp(dt):
    return dt.astimezone(ET).strftime('%Y-%m-%d %H:%M ET')


def design_cells(text, when=None):   # when: unused, kept for callers
    g = design_gaps(text)
    if g is None:
        return ['n/a (redirect)', '']
    return ['yes', ''] if not g else ['no', '; '.join(g)]


def is_agent_summary(summary):
    s = (summary or '').strip()
    return bool(s) and not re.fullmatch(r'/\*.*?\*/\s*', s)


def url(title):
    return 'https://www.gem.wiki/' + title.replace(' ', '_')


def _gws(config, *args, resource=('values',)):
    env = dict(os.environ, GOOGLE_WORKSPACE_CLI_CONFIG_DIR=os.path.expanduser(f'~/.config/{config}'),
               GOOGLE_WORKSPACE_CLI_KEYRING_BACKEND='file')
    p = subprocess.run(['gws', 'sheets', 'spreadsheets', *resource, *args], capture_output=True, text=True, env=env)
    if p.returncode != 0:
        raise RuntimeError(f'gws {args[0]} failed: {p.stderr.strip()[:300]}')
    out = p.stdout
    return json.loads(out[out.index('{'):])


def tab_range(cells):
    """A1 range on the log tab, under whatever name it has right now."""
    r = _gws('gws-gem', 'get', '--params', json.dumps({'spreadsheetId': SHEET_ID,
             'fields': 'sheets.properties(sheetId,title)'}), resource=())
    for s in r['sheets']:
        if s['properties']['sheetId'] == TAB_GID:
            return "'" + s['properties']['title'].replace("'", "''") + "'!" + cells
    raise RuntimeError(f'the wiki log tab (gid {TAB_GID}) is not in the backend sheet')


def read_tab():
    r = _gws('gws-gem', 'get', '--params', json.dumps({'spreadsheetId': SHEET_ID, 'range': tab_range('A:F'),
                                                        'valueRenderOption': 'FORMULA'}))
    return r.get('values', [])


def merge(entries, rows):
    """entries: [{'title','date','reason'[,'design']}] newest last; 'reason' may be None (design only).
    Returns (updates {rownum: row}, appends [row])."""
    index = {r[0]: i + 1 for i, r in enumerate(rows) if r and i > 0}   # title -> 1-based sheet row
    cur = {r[0]: (list(r) + [''] * 6)[:6] for r in rows[1:] if r}
    updates, appends, fresh = {}, [], {}
    for e in entries:
        t = e['title']
        row = fresh.get(t) or updates.get(index.get(t)) or cur.get(t) or [t, url(t), '', '', '', '']
        reasons = [x.strip() for x in str(row[3]).split(';') if x.strip()]
        if e.get('reason'):
            if e['reason'] in reasons:
                reasons.remove(e['reason'])
            reasons.insert(0, e['reason'])
        date = max(str(row[2]), e['date']) if e.get('date') else row[2]
        row = [t, url(t), date, '; '.join(reasons)] + (e.get('design') or list(row[4:6]))
        if t in index:
            updates[index[t]] = row
        else:
            fresh[t] = row
    appends = list(fresh.values())
    return updates, appends


def write(updates, appends, header_ok=True):
    tab = tab_range('')
    data = [{'range': f"{tab}A{n}:F{n}", 'values': [row]} for n, row in sorted(updates.items())]
    if not header_ok:
        data.insert(0, {'range': f"{tab}A1:F1", 'values': [HEADER]})
    if data:
        _gws('gws-gem-write', 'batchUpdate', '--params', json.dumps({'spreadsheetId': SHEET_ID}),
             '--json', json.dumps({'valueInputOption': 'RAW', 'data': data}))
    for i in range(0, len(appends), 500):
        _gws('gws-gem-write', 'append', '--params', json.dumps({
            'spreadsheetId': SHEET_ID, 'range': f"{tab}A:F", 'valueInputOption': 'RAW',
            'insertDataOption': 'INSERT_ROWS'}), '--json', json.dumps({'values': appends[i:i + 500]}))


def upsert(entries):
    rows = read_tab()
    if any(str(c).startswith('=') for r in rows for c in r):   # never write over a formula
        raise RuntimeError(f'the wiki log tab holds a formula cell; not writing')
    updates, appends = merge(entries, rows)
    write(updates, appends, header_ok=bool(rows) and rows[0][:6] == HEADER)
    return updates, appends


def _pending():
    if not PENDING.exists():
        return []
    return [json.loads(l) for l in PENDING.read_text().splitlines() if l.strip()]


def record(title, summary, text=None):
    """Called by wiki_save.save() after a successful save, with the text saved. Never raises."""
    if ':' in title.split(' ')[0]:   # MediaWiki:, File:, Template: pages are not pipeline pages
        return
    now = stamp(datetime.now(ET))
    entry = {'title': title, 'date': now, 'reason': reason(summary)}
    if text is not None:
        entry['design'] = design_cells(text, now)
    entries = _pending() + [entry]
    try:
        upsert(entries)
        if PENDING.exists():
            PENDING.unlink()
    except Exception as e:  # the wiki save already happened; keep the entry for the next call
        PENDING.parent.mkdir(exist_ok=True)
        with PENDING.open('a') as f:
            f.write(json.dumps(entry) + '\n')
        print(f'WARNING: wiki log tab not updated for {title} ({e}); queued in {PENDING}', file=sys.stderr)


def from_history(since):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'oil-gas-data-ops' / 'gem-wiki'))
    import gemwiki as g
    s = g.session(login=True)
    contribs = g.user_contribs(s, 'Baird Langenbrunner', end=f'{since}T00:00:00Z')
    edits = sorted((c for c in contribs if c.get('ns', 0) == 0 and is_agent_summary(c.get('comment'))
                    and is_pipeline_page(c['title'])),
                   key=lambda c: c['timestamp'])
    out = []
    for c in edits:
        ts = datetime.strptime(c['timestamp'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        out.append({'title': c['title'], 'date': stamp(ts),
                    'reason': reason(c['comment'])})
    return out


def gaps(entries, rows):
    """The history entries the tab does not show: a page not listed, or an edit newer than its row's date.
    An edit stamped up to two minutes after the row's date is the same save (the wiki and this machine keep their own clocks)."""
    listed = {r[0]: (list(r) + [''] * 6)[2] for r in rows[1:] if r}

    def when(s):
        try:
            return datetime.strptime(str(s)[:16], '%Y-%m-%d %H:%M')
        except ValueError:
            return datetime.min
    return [e for e in entries if e['title'] not in listed
            or (when(e['date']) - when(listed[e['title']])).total_seconds() > 120]


def live_texts(titles):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'oil-gas-data-ops' / 'gem-wiki'))
    import gemwiki as g
    s, out = g.session(login=True), {}
    for i in range(0, len(titles), 50):
        r = g.get(s, action='query', prop='revisions', rvprop='content|timestamp', rvslots='main',
                  titles='|'.join(titles[i:i + 50]), formatversion=2)
        for p in r['query']['pages']:
            if p.get('missing'):
                out[p['title']] = ('', None)
                continue
            rv = p['revisions'][0]
            ts = datetime.strptime(rv['timestamp'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
            out[p['title']] = (rv['slots']['main']['content'], stamp(ts))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rebuild', action='store_true')
    ap.add_argument('--since', default='2026-07-01')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--flush', action='store_true')
    ap.add_argument('--design', action='store_true', help='re-check every listed page against the current design')
    ap.add_argument('--gaps', action='store_true', help='list agent edits the tab does not show; --apply adds them')
    a = ap.parse_args()
    if a.flush:
        p = _pending()
        if p:
            upsert(p); PENDING.unlink()
        print(f'flushed {len(p)} entries')
        return
    if not (a.rebuild or a.design or a.gaps):
        ap.error('--rebuild, --design, --gaps or --flush')
    if a.gaps:
        found = gaps(from_history(a.since), read_tab())
        titles = sorted({e['title'] for e in found})
        print(f'{len(titles)} pages have edits since {a.since} that the tab does not show')
        for e in found:
            print(' | '.join((e['title'], e['date'], e['reason'])))
        if a.apply and found:
            texts = live_texts(titles)
            u, new = upsert(found + [{'title': k, 'design': design_cells(v)} for k, (v, _) in texts.items() if v])
            print(f'{len(u)} rows updated, {len(new)} added')
        return
    rows = read_tab()
    entries = from_history(a.since) if a.rebuild else []
    if a.design:
        texts = live_texts(sorted({r[0] for r in rows[1:] if r} | {e['title'] for e in entries}))
        entries += [{'title': k, 'design': design_cells(v, when)} for k, (v, when) in texts.items()]
        print('new design:', {x: sum(1 for e in entries if e.get('design', [''])[0].split(',')[0] == x) for x in ('yes', 'no', 'n/a (redirect)')})
    updates, appends = merge(entries, rows)
    print(f'{len(entries)} agent edits on {len({e["title"] for e in entries})} pages; '
          f'{len(updates)} rows to update, {len(appends)} to add')
    for r in (list(updates.values()) + appends)[:15]:
        print(' | '.join(r))
    if a.apply:
        write(updates, appends, header_ok=bool(rows) and rows[0][:6] == HEADER)
        after = read_tab()
        print(f'the wiki log tab now holds {len(after) - 1} pages')


if __name__ == '__main__':
    main()
