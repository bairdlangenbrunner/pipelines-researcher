#!/usr/bin/env python3
"""Keep the backend sheet's `Research coverage` tab current: which countries have had a comprehensive pass, per fuel.

    python scripts/research_coverage.py show --country "Canada"
    python scripts/research_coverage.py set --country "Canada" --fuel products --status "in progress" [--note "..."] [--dry-run]

Standing permission covers the AI-assisted columns, Notes, and LastUpdated on this tab only (Baird 2026-12-27).
The manual columns belong to the researchers: `--manual` is for when Baird says a manual pass is finished.
"""
import argparse, datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wiki_log import SHEET_ID, _gws

TAB = 'Research coverage'
FUELS = {'gas': 'Gas', 'crude': 'Crude oil', 'ngl': 'NGL and LPG', 'products': 'Refined products', 'petrochemicals': 'Petrochemicals'}
STATUSES = ('in progress', 'done')


def letter(i):
    return chr(65 + i)   # the tab has 13 columns


def plan(rows, country, fuels, status, note='', manual=False, force=False, today=None):
    """Cells to write as {A1: value}. Finds the row and columns by name; adds a row for a new country."""
    header = rows[1]
    names = [r[0] if r else '' for r in rows]
    n = names.index(country, 2) + 1 if country in names[2:] else len(rows) + 1
    cur = (list(rows[n - 1]) if n <= len(rows) else []) + [''] * len(header)
    cells = {} if n <= len(rows) else {f'A{n}': country}
    for f in fuels:
        col = header.index(f"{FUELS[f]}: {'manual' if manual else 'AI-assisted'}")
        if cur[col] == 'done' and status != 'done' and not force:
            raise SystemExit(f'{country} {f} is already done; use --force to reopen it')
        if cur[col] != status:
            cells[f'{letter(col)}{n}'] = status
    c = header.index('Notes')
    if note and note not in str(cur[c]):
        cells[f'{letter(c)}{n}'] = f'{cur[c]} {note}'.strip()
    if cells:
        serial = ((today or datetime.date.today()) - datetime.date(1899, 12, 30)).days
        cells[f"{letter(header.index('LastUpdated'))}{n}"] = serial
    return cells


def read():
    return _gws('gws-gem', 'get', '--params', json.dumps(
        {'spreadsheetId': SHEET_ID, 'range': f"'{TAB}'!A:M", 'valueRenderOption': 'FORMULA'}))['values']


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('action', choices=['show', 'set'])
    p.add_argument('--country', required=True, help="as the tracker's CountriesOrAreas spells it")
    p.add_argument('--fuel', nargs='+', choices=list(FUELS), default=[])
    p.add_argument('--status', choices=STATUSES)
    p.add_argument('--note', default='')
    p.add_argument('--manual', action='store_true', help='write the manual column; only when Baird says so')
    p.add_argument('--force', action='store_true', help='allow done to go back to in progress')
    p.add_argument('--dry-run', action='store_true')
    a = p.parse_args()
    rows = read()
    if a.action == 'show':
        row = next((r for r in rows[2:] if r and r[0] == a.country), None)
        print('no row for ' + a.country if row is None else '\n'.join(f'{h}: {v}' for h, v in zip(rows[1], row) if v != ''))
        return
    if not a.fuel or not a.status:
        p.error('set needs --fuel and --status')
    cells = plan(rows, a.country, a.fuel, a.status, a.note, a.manual, a.force)
    print(json.dumps(cells, ensure_ascii=False) if cells else 'nothing to change')
    if a.dry_run or not cells:
        return
    _gws('gws-gem-write', 'batchUpdate', '--params', json.dumps({'spreadsheetId': SHEET_ID}), '--json', json.dumps(
        {'valueInputOption': 'RAW', 'data': [{'range': f"'{TAB}'!{k}", 'values': [[v]]} for k, v in cells.items()]}))
    if plan(read(), a.country, a.fuel, a.status, a.note, a.manual, a.force):
        sys.exit('read-back does not match; check the tab')
    print('written and read back')


if __name__ == '__main__':
    main()
